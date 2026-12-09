import json
import os
import re
import streamlit as st
import google.generativeai as genai

st.set_page_config(
    page_title="Human Post Editor & SEO Tool",
    page_icon="📝",
    layout="wide",
)

st.title("📝 Gemini Human-Style Blog Post & SEO Editor")
st.caption("Apni raw ya AI post paste karein aur ek click me SEO + Blogger HTML paayein.")


def clean_html_output(text: str) -> str:
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:html)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def count_html_words(html_str: str) -> int:
    text_only = re.sub(r"<[^>]+>", " ", html_str)
    return len(text_only.split())


def build_combined_bundle(seo_title: str, meta_desc: str, html_body: str) -> str:
    return (
        f"SEO TITLE:\n{seo_title}\n\n"
        f"META DESCRIPTION:\n{meta_desc}\n\n"
        f"BLOGGER HTML POST:\n{html_body}"
    )


# 1. API Key Management (Secrets / Env first, then Sidebar input)
default_key = os.getenv("GEMINI_API_KEY") or st.secrets.get("GEMINI_API_KEY", "")
api_key = st.sidebar.text_input(
    "Gemini API Key",
    value=default_key,
    type="password",
    help="Apni Gemini API key yahan dalein (ya Secrets/Env me set karein).",
)

style_mode = st.sidebar.selectbox(
    "Writing Style",
    ["Conversational & Helpful", "Practical Guide", "Story / Relatable Tone"],
)

length_mode = st.sidebar.selectbox(
    "Length Control",
    [
        "Keep Same Length or Longer (Recommended)",
        "Expand with More Examples & Depth",
    ],
)

temperature = st.sidebar.slider(
    "Creativity (Temperature)",
    min_value=0.2,
    max_value=1.0,
    value=0.7,
    step=0.1,
)

if not api_key:
    st.info("Shuru karne ke liye sidebar me apni Gemini API Key dalein.")
    st.stop()

try:
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-2.5-flash")
except Exception as e:
    st.error(f"API configure karne me dikkat aayi: {e}")
    st.stop()

raw_content = st.text_area(
    "Yahan apni raw ya AI post paste karein:",
    height=280,
    placeholder="Apna draft yahan paste karein...",
)

input_words = len(raw_content.split()) if raw_content.strip() else 0
target_min_words = max(input_words, 500) if length_mode.startswith("Expand") else max(input_words, 300)

col1, col2 = st.columns([1, 5])
with col1:
    submit_btn = st.button("Edit & Generate SEO Pack", type="primary")
with col2:
    if raw_content.strip():
        st.caption(f"Input words: {input_words} | Target min words: ~{target_min_words}")

if submit_btn:
    if not raw_content.strip():
        st.warning("Kripya edit karne ke liye pehle content paste karein.")
        st.stop()

    length_instruction = (
        f"CRITICAL LENGTH RULE: Do NOT shorten, summarize, or condense the post. "
        f"The rewritten 'html_content' MUST contain AT LEAST {input_words} words (aim for {input_words} to {int(input_words * 1.25)} words). "
        f"Keep all points, explanations, and details from the original draft, expanding naturally with relatable examples so word count does not drop."
    )

    prompt = f"""
You are an experienced human Hindi blogger and SEO strategist.
Rewrite and edit the following draft so it reads naturally, warmly, and like a real human writer—not AI-generated text. Also generate SEO metadata.

{length_instruction}

Return your response strictly as a valid JSON object with these exact keys:
- "seo_title": Catchy, high-CTR SEO title in Hindi (50-60 characters max, no clickbait).
- "meta_description": Engaging Blogger search description in Hindi (140-155 characters max) summarizing the value and including the main keyword naturally.
- "html_content": The full rewritten blog post in clean raw HTML.

Rules for "html_content":
1. Language: Natural, clear, conversational Hindi. Avoid robotic/AI clichés like 'निष्कर्ष', 'इसके अलावा', 'गहन अध्ययन', 'आज के डिजिटल युग में'.
2. Tone/Style: {style_mode}. Use relatable Indian/everyday examples, smooth transitions, and occasional natural questions where helpful.
3. Formatting: Use ONLY raw HTML tags (<h2>, <h3>, <p>, <strong>, <ul>, <li>, <div>). Do NOT include <html>, <head>, <body>, or markdown ```html fences.
4. Structure: Start with a short highlighted 'Key Takeaways' box (using a simple styled <div> with light background and border), keep paragraphs concise (2-3 lines), and preserve core SEO topics naturally without keyword stuffing.

Original Draft ({input_words} words):
{raw_content}
"""

    try:
        with st.spinner("Post humanize ho rahi hai aur SEO ban raha hai..."):
            response = model.generate_content(
                prompt,
                generation_config=genai.GenerationConfig(
                    temperature=temperature,
                    max_output_tokens=8192,
                    response_mime_type="application/json",
                ),
            )

        raw_json = getattr(response, "text", "") or ""
        if not raw_json.strip():
            st.error("Model se koi output nahi aaya. Dobara try karein.")
            st.stop()

        data = json.loads(raw_json)
        seo_title = data.get("seo_title", "").strip()
        meta_desc = data.get("meta_description", "").strip()
        final_html = clean_html_output(data.get("html_content", ""))
        output_words = count_html_words(final_html)

        combined_text = build_combined_bundle(
            seo_title=seo_title,
            meta_desc=meta_desc,
            html_body=final_html,
        )

        # --- Word Count Comparison ---
        m1, m2, m3 = st.columns(3)
        m1.metric("Input Words", input_words)
        m2.metric("Output Post Words", output_words, delta=output_words - input_words)
        m3.metric("SEO Title / Meta Chars", f"{len(seo_title)} / {len(meta_desc)}")

        st.divider()

        # --- One-Click Combined Copy Section ---
        st.subheader("📋 Ek Saath Copy Karein (SEO + HTML)")
        st.caption("Is box ke top-right copy icon se poora bundle ek hi baar me copy ho jayega.")
        st.code(combined_text, language="text")

        st.divider()

        # --- Preview & Raw HTML Tabs ---
        tab_preview, tab_html = st.tabs(["✨ Rendered Preview", "🧩 Only HTML (For Blogger)"])

        with tab_preview:
            st.markdown(final_html, unsafe_allow_html=True)

        with tab_html:
            st.code(final_html, language="html")

    except json.JSONDecodeError:
        st.error("Response parse karne me dikkat aayi (shayad output bahut lamba tha). Kripya dubara try karein.")
    except Exception as e:
        st.error(f"Post edit karte waqt error aaya: {e}")
