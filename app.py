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
st.caption("Apni raw ya AI post paste karein aur Blogger ke liye humanized HTML, SEO Title, Meta Description aur Featured Image Prompt paayein.")


def clean_html_output(text: str) -> str:
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:html)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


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

col1, col2 = st.columns([1, 5])
with col1:
    submit_btn = st.button("Edit & Generate SEO Pack", type="primary")
with col2:
    if raw_content.strip():
        st.caption(f"Input words: {len(raw_content.split())}")

if submit_btn:
    if not raw_content.strip():
        st.warning("Kripya edit karne ke liye pehle content paste karein.")
        st.stop()

    prompt = f"""
You are an experienced human Hindi blogger, SEO strategist, and visual content director.
Rewrite and edit the following draft so it reads naturally, warmly, and like a real human writer—not AI-generated text. Also generate SEO metadata and a featured image prompt.

Return your response strictly as a valid JSON object with these exact keys:
- "seo_title": Catchy, high-CTR SEO title in Hindi (50-60 characters max, no clickbait).
- "meta_description": Engaging Blogger search description in Hindi (140-155 characters max) summarizing the value and including the main keyword naturally.
- "image_prompt": A detailed English prompt for an AI image generator (like Imagen / Nano Banana / Midjourney) to create a clean, 16:9 blog featured image with no text clutter.
- "html_content": The rewritten blog post in clean raw HTML.

Rules for "html_content":
1. Language: Natural, clear, conversational Hindi. Avoid robotic/AI clichés like 'निष्कर्ष', 'इसके अलावा', 'गहन अध्ययन', 'आज के डिजिटल युग में'.
2. Tone/Style: {style_mode}. Use relatable Indian/everyday examples, smooth transitions, and occasional natural questions where helpful.
3. Formatting: Use ONLY raw HTML tags (<h2>, <h3>, <p>, <strong>, <ul>, <li>, <div>). Do NOT include <html>, <head>, <body>, or markdown ```html fences.
4. Structure: Start with a short highlighted 'Key Takeaways' box (using a simple styled <div> with light background and border), keep paragraphs concise (2-3 lines), and preserve core SEO topics naturally without keyword stuffing.

Original Draft:
{raw_content}
"""

    try:
        with st.spinner("Post humanize ho rahi hai aur SEO assets ban rahe hain..."):
            response = model.generate_content(
                prompt,
                generation_config=genai.GenerationConfig(
                    temperature=temperature,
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
        image_prompt = data.get("image_prompt", "").strip()
        final_html = clean_html_output(data.get("html_content", ""))

        # --- SEO & Media Assets Section ---
        st.subheader("🎯 SEO & Featured Image Assets")

        seo_col1, seo_col2 = st.columns(2)
        with seo_col1:
            st.markdown(f"**SEO Title** (`{len(seo_title)} chars`)")
            st.code(seo_title, language="text")

        with seo_col2:
            st.markdown(f"**Meta Description** (`{len(meta_desc)} chars`)")
            st.code(meta_desc, language="text")

        st.markdown("**🖼️ Featured Image Prompt (16:9)**")
        st.code(image_prompt, language="text")

        st.divider()

        # --- Blog Post Preview & HTML ---
        tab_preview, tab_html = st.tabs(["✨ Rendered Preview", "📋 Raw HTML (For Blogger)"])

        with tab_preview:
            st.markdown(final_html, unsafe_allow_html=True)

        with tab_html:
            st.code(final_html, language="html")
            st.caption(f"HTML length: {len(final_html)} characters")

    except json.JSONDecodeError:
        st.error("Response parse karne me dikkat aayi. Kripya dubara button dabayein.")
    except Exception as e:
        st.error(f"Post edit karte waqt error aaya: {e}")
