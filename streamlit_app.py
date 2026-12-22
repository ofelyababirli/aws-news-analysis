"""News Translator & Sentiment Analyzer
Homework 4 - Data Engineering 1 (CEU)

Pipeline for every article:
  1. Amazon Translate   -> translate the article (any language) into English
  2. Amazon Comprehend  -> detect sentiment of the English text
  3. Amazon S3          -> save the result as a JSON file in the bucket

Credentials are NEVER written in this file. boto3 reads them from the
environment variables AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY /
AWS_DEFAULT_REGION (from .env locally, from Secrets on Streamlit Cloud).
"""

import hmac
import json
import os
import time
from datetime import datetime, timezone

import boto3
import pandas as pd
import streamlit as st
from botocore.exceptions import ClientError

st.set_page_config(page_title="News Translator & Sentiment", page_icon="📰", layout="wide")

# ---------------------------------------------------------------------------
# 1) LOGIN - nothing below st.stop() runs until the password is correct
# ---------------------------------------------------------------------------
def check_login() -> bool:
    if st.session_state.get("logged_in"):
        return True

    st.title("🔒 Login")
    with st.form("login"):
        user = st.text_input("Username")
        pwd = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in")

    if submitted:
        ok_user = hmac.compare_digest(user, os.environ.get("APP_USERNAME", ""))
        ok_pwd = hmac.compare_digest(pwd, os.environ.get("APP_PASSWORD", ""))
        if ok_user and ok_pwd and os.environ.get("APP_PASSWORD"):
            st.session_state["logged_in"] = True
            st.rerun()
        else:
            st.error("Wrong username or password.")
    return False


if not check_login():
    st.stop()

# ---------------------------------------------------------------------------
# 2) AWS CLIENTS - region eu-west-1, credentials from environment variables
# ---------------------------------------------------------------------------
REGION = os.environ.get("AWS_DEFAULT_REGION", "eu-west-1")
BUCKET = os.environ.get("S3_BUCKET", "")


@st.cache_resource
def get_clients():
    return {
        "translate": boto3.client("translate", region_name=REGION),
        "comprehend": boto3.client("comprehend", region_name=REGION),
        "s3": boto3.client("s3", region_name=REGION),
    }


clients = get_clients()

# ---------------------------------------------------------------------------
# 3) PRICE TABLE (USD, eu-west-1, on-demand list prices)
# ---------------------------------------------------------------------------
PRICES = {
    # Translate: $15 per 1 million characters
    "translate_per_char": 15 / 1_000_000,
    # Comprehend sentiment: $0.0001 per unit, 1 unit = 100 characters, min 3 units
    "comprehend_per_unit": 0.0001,
    # S3 PUT request: $0.005 per 1,000 requests (storage of tiny JSON ~ $0)
    "s3_put_per_request": 0.005 / 1000,
    "s3_get_per_request": 0.0004 / 1000,
}

# ---------------------------------------------------------------------------
# 4) CALL LOG for the "Under the hood" panel
# ---------------------------------------------------------------------------
if "calls" not in st.session_state:
    st.session_state["calls"] = []
if "results" not in st.session_state:
    st.session_state["results"] = []


def log_call(service, operation, response, latency_ms, cost, ok=True, error=""):
    request_id = ""
    if response is not None:
        request_id = response.get("ResponseMetadata", {}).get("RequestId", "")
    st.session_state["calls"].append(
        {
            "time": datetime.now(timezone.utc).strftime("%H:%M:%S"),
            "service": service,
            "operation": operation,
            "request_id": request_id,
            "latency_ms": round(latency_ms, 1),
            "est_cost_usd": round(cost, 6),
            "status": "OK" if ok else f"ERROR {error}",
        }
    )


def aws_call(service, operation, cost, **kwargs):
    """Call any boto3 operation, time it, log it, and handle ClientError."""
    client = clients[service]
    start = time.perf_counter()
    try:
        response = getattr(client, operation)(**kwargs)
        latency = (time.perf_counter() - start) * 1000
        log_call(service, operation, response, latency, cost)
        return response
    except ClientError as e:
        latency = (time.perf_counter() - start) * 1000
        code = e.response.get("Error", {}).get("Code", "Unknown")
        msg = e.response.get("Error", {}).get("Message", "")
        req_id = e.response.get("ResponseMetadata", {}).get("RequestId", "")
        log_call(service, operation, {"ResponseMetadata": {"RequestId": req_id}},
                 latency, 0.0, ok=False, error=code)
        st.error(f"AWS error in {service}.{operation}: **{code}** – {msg}")
        return None


def truncate_bytes(text: str, max_bytes: int) -> str:
    """AWS limits are in bytes (UTF-8), so cut safely by bytes."""
    encoded = text.encode("utf-8")[:max_bytes]
    return encoded.decode("utf-8", errors="ignore")


# ---------------------------------------------------------------------------
# 5) THE PIPELINE
# ---------------------------------------------------------------------------
def analyze_article(title: str, source: str, text: str):
    text = truncate_bytes(text.strip(), 9000)  # Translate limit is 10,000 bytes

    # --- Step 1: Amazon Translate (auto-detect source language -> English)
    tr = aws_call(
        "translate", "translate_text",
        cost=len(text) * PRICES["translate_per_char"],
        Text=text, SourceLanguageCode="auto", TargetLanguageCode="en",
    )
    if tr is None:
        return None
    english = tr["TranslatedText"]
    src_lang = tr["SourceLanguageCode"]

    # --- Step 2: Amazon Comprehend sentiment on the English text
    english_for_sentiment = truncate_bytes(english, 4900)  # 5,000 byte limit
    units = max(3, -(-len(english_for_sentiment) // 100))
    se = aws_call(
        "comprehend", "detect_sentiment",
        cost=units * PRICES["comprehend_per_unit"],
        Text=english_for_sentiment, LanguageCode="en",
    )
    if se is None:
        return None
    scores = se["SentimentScore"]

    result = {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "title": title,
        "source": source,
        "source_language": src_lang,
        "original_chars": len(text),
        "english_chars": len(english),
        "sentiment": se["Sentiment"],
        "positive": round(scores["Positive"], 4),
        "negative": round(scores["Negative"], 4),
        "neutral": round(scores["Neutral"], 4),
        "mixed": round(scores["Mixed"], 4),
        "english_text": english,
    }

    # --- Step 3: Amazon S3 - save the result as JSON
    key = f"results/{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')}.json"
    put = aws_call(
        "s3", "put_object",
        cost=PRICES["s3_put_per_request"],
        Bucket=BUCKET, Key=key,
        Body=json.dumps(result, ensure_ascii=False).encode("utf-8"),
        ContentType="application/json",
    )
    result["s3_key"] = key if put is not None else ""
    return result


# ---------------------------------------------------------------------------
# 6) USER INTERFACE
# ---------------------------------------------------------------------------
st.title("📰 How do different countries report the same G20 summit?")
st.caption(
    "Paste a news article in any language → **Amazon Translate** turns it into English → "
    "**Amazon Comprehend** detects its sentiment → **Amazon S3** stores the result."
)

with st.sidebar:
    st.write(f"Logged in as **{os.environ.get('APP_USERNAME', '')}**")
    st.write(f"Region: `{REGION}`")
    st.write(f"Bucket: `{BUCKET or 'NOT SET'}`")
    if st.button("Log out"):
        st.session_state["logged_in"] = False
        st.rerun()

tab_analyze, tab_results, tab_s3 = st.tabs(["Analyze article", "Results", "Saved in S3"])

with tab_analyze:
    title = st.text_input("Article title (short label)")
    source = st.text_input("Source / outlet and URL (e.g. BBC – https://...)")
    text = st.text_area("Article text (any language)", height=250)
    if st.button("Analyze", type="primary"):
        if not text.strip():
            st.warning("Please paste some article text first.")
        elif not BUCKET:
            st.warning("S3_BUCKET environment variable is not set.")
        else:
            with st.spinner("Calling Translate → Comprehend → S3 ..."):
                res = analyze_article(title or "untitled", source, text)
            if res:
                st.session_state["results"].append(res)
                st.success(
                    f"Language: **{res['source_language']}** · "
                    f"Sentiment: **{res['sentiment']}** · saved to `{res['s3_key']}`"
                )
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Positive", f"{res['positive']:.2f}")
                c2.metric("Negative", f"{res['negative']:.2f}")
                c3.metric("Neutral", f"{res['neutral']:.2f}")
                c4.metric("Mixed", f"{res['mixed']:.2f}")
                with st.expander("English translation"):
                    st.write(res["english_text"])

with tab_results:
    if st.session_state["results"]:
        df = pd.DataFrame(st.session_state["results"])
        st.dataframe(df.drop(columns=["english_text"]), use_container_width=True)
        st.bar_chart(df.groupby("source_language")[["positive", "negative", "neutral"]].mean())
        st.download_button(
            "Download results CSV", df.to_csv(index=False).encode("utf-8"),
            "results.csv", "text/csv",
        )
    else:
        st.info("No results in this session yet. Use the 'Saved in S3' tab to load earlier ones.")

with tab_s3:
    st.write("Load every result that was saved to S3 (also from earlier sessions).")
    if st.button("Load all results from S3"):
        listing = aws_call("s3", "list_objects_v2", cost=PRICES["s3_put_per_request"],
                           Bucket=BUCKET, Prefix="results/")
        rows = []
        if listing:
            for obj in listing.get("Contents", []):
                got = aws_call("s3", "get_object", cost=PRICES["s3_get_per_request"],
                               Bucket=BUCKET, Key=obj["Key"])
                if got:
                    rows.append(json.loads(got["Body"].read()))
        if rows:
            all_df = pd.DataFrame(rows)
            st.session_state["s3_df"] = all_df
        else:
            st.info("No saved results found.")
    if "s3_df" in st.session_state:
        all_df = st.session_state["s3_df"]
        st.write(f"**{len(all_df)} articles** saved in S3")
        st.dataframe(all_df.drop(columns=["english_text"], errors="ignore"),
                     use_container_width=True)
        st.download_button(
            "Download ALL results CSV", all_df.to_csv(index=False).encode("utf-8"),
            "all_results.csv", "text/csv",
        )

# ---------------------------------------------------------------------------
# 7) UNDER THE HOOD panel
# ---------------------------------------------------------------------------
st.divider()
with st.expander("🔧 Under the hood – every AWS call", expanded=False):
    calls = st.session_state["calls"]
    if calls:
        calls_df = pd.DataFrame(calls)
        st.dataframe(calls_df, use_container_width=True)
        ok = calls_df[calls_df["status"] == "OK"]
        st.write(
            f"Successful calls: **{len(ok)}** · "
            f"Estimated cost this session: **${calls_df['est_cost_usd'].sum():.5f}**"
        )
        st.write(ok.groupby("service").size().rename("successful calls"))
        st.download_button(
            "Download call log CSV", calls_df.to_csv(index=False).encode("utf-8"),
            "call_log.csv", "text/csv",
        )
    else:
        st.write("No AWS calls yet.")