import streamlit as st

st.set_page_config(
    page_title="AI Sales Copy for Industrial Suppliers",
    page_icon="🚀",
    layout="wide"
)

import os
import json
from datetime import datetime
from dotenv import load_dotenv
from openai import OpenAI

# -----------------------------
# Load environment variables
# -----------------------------
load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")

if not api_key:
    try:
        api_key = st.secrets["OPENAI_API_KEY"]
    except Exception:
        api_key = None

if not api_key:
    st.error("OPENAI_API_KEY not found. Add it to .env locally or Streamlit secrets online.")
    st.stop()

client = OpenAI(api_key=api_key)

# -----------------------------
# Constants
# -----------------------------
HISTORY_FILE = "history.json"
FREE_LIMIT = 3

NICHE_GUIDANCE = {
    "General": "Write broadly for a general business audience.",
    "E-commerce": "Focus on online sales, fast benefits, convenience, trust, and conversion.",
    "Real Estate": "Use persuasive but credible property marketing language. Emphasize lifestyle, location, and value.",
    "Industrial / B2B": "Use professional B2B language. Focus on reliability, durability, efficiency, compliance, and ROI.",
    "Beauty / Wellness": "Use benefit-driven consumer language. Focus on confidence, results, and ease of use.",
    "Food / Beverage": "Use appetizing, vivid language. Focus on taste, freshness, convenience, and customer enjoyment."
}

OUTPUT_STYLE_GUIDANCE = {
    "Concise": "Keep each section short and direct.",
    "Balanced": "Keep the writing persuasive, informative, and moderate in length.",
    "Detailed": "Provide more detail, while staying clear and practical."
}

# -----------------------------
# Helpers
# -----------------------------
def load_history():
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []

def save_to_history(entry):
    history = load_history()
    history.insert(0, entry)
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2, ensure_ascii=False)

def build_prompt(product_name, product_description, target_customer, tone, goal, platform, niche, output_style, max_words):
    niche_instruction = NICHE_GUIDANCE.get(niche, NICHE_GUIDANCE["General"])
    style_instruction = OUTPUT_STYLE_GUIDANCE.get(output_style, OUTPUT_STYLE_GUIDANCE["Balanced"])

    return f"""
You are an expert sales copywriter.

Your job is to create persuasive but credible sales content for the product below.

Product Name:
{product_name}

Product Description:
{product_description}

Target Customer:
{target_customer}

Tone:
{tone}

Main Goal:
{goal}

Platform:
{platform}

Business Niche:
{niche}

Niche Guidance:
{niche_instruction}

Output Style:
{output_style}

Style Guidance:
{style_instruction}

Instructions:
1. Write in clear English.
2. Focus on customer benefits, not only product features.
3. Avoid fake-sounding hype.
4. Make the copy practical and usable in a real business setting.
5. Keep the total output around {max_words} words maximum.
6. Match the wording to the selected niche and audience.
7. Keep the headline punchy.
8. Make the WhatsApp message conversational.
9. Make the email follow-up professional and usable.

Return the output in this exact format:

Headline:
<one strong headline>

Short Ad Copy:
<one short ad copy paragraph>

WhatsApp Message:
<one short WhatsApp sales message>

Email Follow-up:
<one short follow-up email>
""".strip()

def parse_result(result):
    headline = ""
    ad_copy = ""
    whatsapp = ""
    email = ""

    current_section = None
    lines = result.splitlines()

    for raw_line in lines:
        line = raw_line.strip()

        if line.startswith("Headline:"):
            current_section = "headline"
            content = line.replace("Headline:", "", 1).strip()
            if content:
                headline += content + "\n"
            continue

        if line.startswith("Short Ad Copy:"):
            current_section = "ad_copy"
            content = line.replace("Short Ad Copy:", "", 1).strip()
            if content:
                ad_copy += content + "\n"
            continue

        if line.startswith("WhatsApp Message:"):
            current_section = "whatsapp"
            content = line.replace("WhatsApp Message:", "", 1).strip()
            if content:
                whatsapp += content + "\n"
            continue

        if line.startswith("Email Follow-up:"):
            current_section = "email"
            content = line.replace("Email Follow-up:", "", 1).strip()
            if content:
                email += content + "\n"
            continue

        if current_section == "headline":
            headline += raw_line + "\n"
        elif current_section == "ad_copy":
            ad_copy += raw_line + "\n"
        elif current_section == "whatsapp":
            whatsapp += raw_line + "\n"
        elif current_section == "email":
            email += raw_line + "\n"

    return {
        "headline": headline.strip(),
        "ad_copy": ad_copy.strip(),
        "whatsapp": whatsapp.strip(),
        "email": email.strip(),
    }

def make_download_text(parsed, meta):
    return f"""AI Sales Copy Result

Generated At: {meta['created_at']}
Product Name: {meta['product_name']}
Niche: {meta['niche']}
Target Customer: {meta['target_customer']}
Tone: {meta['tone']}
Goal: {meta['goal']}
Platform: {meta['platform']}
Output Style: {meta['output_style']}

Headline:
{parsed['headline']}

Short Ad Copy:
{parsed['ad_copy']}

WhatsApp Message:
{parsed['whatsapp']}

Email Follow-up:
{parsed['email']}
"""

# -----------------------------
# Session state defaults
# -----------------------------
if "latest_result" not in st.session_state:
    st.session_state.latest_result = None

if "latest_parsed" not in st.session_state:
    st.session_state.latest_parsed = None

if "history_refresh_counter" not in st.session_state:
    st.session_state.history_refresh_counter = 0

if "usage_count" not in st.session_state:
    st.session_state.usage_count = 0

# -----------------------------
# Header
# -----------------------------
st.title("🚀 AI Sales Copy for Industrial Suppliers")
st.caption("Generate headlines, ad copy, WhatsApp messages, and follow-up emails for industrial products in seconds.")

st.info(
    "Public demo version. Please use responsibly. "
    "Best for bearings, machinery, spare parts, factory products, and B2B sales outreach."
)

st.divider()

# -----------------------------
# Sidebar
# -----------------------------
st.sidebar.header("⚙️ Settings")

model_name = st.sidebar.selectbox(
    "AI model",
    ["gpt-5.4", "gpt-5.2"],
    index=0
)

max_words = st.sidebar.slider("Output length", 80, 500, 220, 10)

output_style = st.sidebar.selectbox(
    "Writing style",
    ["Concise", "Balanced", "Detailed"],
    index=1
)

st.sidebar.divider()
st.sidebar.subheader("💡 Demo notice")
st.sidebar.write(
    "This is a public demo version. Generated content may be limited for testing."
)

st.sidebar.subheader("📩 Want full access?")
st.sidebar.write("Contact us for premium access, private setup, or team usage.")

# -----------------------------
# Layout
# -----------------------------
left_col, right_col = st.columns([1.3, 1])

with left_col:
    st.subheader("🧾 Describe Your Product")

    product_name = st.text_input("Product Name", placeholder="e.g. Industrial Bearing")

    product_description = st.text_area(
        "Product Description",
        placeholder="Describe the product features, benefits, certifications, materials, use cases, etc.",
        height=150
    )

    target_customer = st.text_input(
        "Target Customer",
        placeholder="e.g. plant managers, maintenance teams, factory technicians"
    )

    niche = st.selectbox(
        "Business Niche",
        ["Industrial / B2B", "General", "E-commerce", "Real Estate", "Beauty / Wellness", "Food / Beverage"],
        index=0
    )

    tone = st.selectbox(
        "Tone",
        ["Professional", "Friendly", "Luxury", "Urgent", "Confident", "Casual"],
        index=0
    )

    goal = st.selectbox(
        "Main Goal",
        ["Get more sales", "Get more enquiries", "Promote product launch", "Retarget existing leads"],
        index=0
    )

    platform = st.selectbox(
        "Platform",
        ["General", "Facebook", "Instagram", "WhatsApp", "Email"],
        index=0
    )

    remaining_uses = FREE_LIMIT - st.session_state.usage_count

    if remaining_uses > 0:
        st.info(f"Free demo uses remaining: {remaining_uses}")
    else:
        st.error("Free demo limit reached. Upgrade to Pro for more access.")

    st.warning("Public demo only. Usage may be limited.")

    generate_button = st.button("✨ Generate Sales Copy", type="primary", use_container_width=True)

with right_col:
    st.subheader("💡 How to get better results")
    st.success(
        "Best inputs include:\n"
        "- materials or certifications\n"
        "- target buyer\n"
        "- product advantage\n"
        "- business niche"
    )

    st.subheader("🎯 Best for")
    st.write(
        "- Industrial suppliers\n"
        "- Machinery sellers\n"
        "- Spare parts distributors\n"
        "- Real estate agents\n"
        "- SME sales teams"
    )

    st.subheader("📌 Example")
    st.code(
        "Product: Bearing\n"
        "Description: Durable industrial bearing for factory machinery, reduced downtime, customer approved.\n"
        "Target customer: Plant managers and technicians",
        language="text"
    )

# -----------------------------
# Generate
# -----------------------------
if generate_button:
    if st.session_state.usage_count >= FREE_LIMIT:
        st.error("You have reached the free demo limit. Upgrade to Pro for more access.")
        st.stop()

    if not product_name or not product_description or not target_customer:
        st.warning("Please fill in Product Name, Product Description, and Target Customer.")
    else:
        prompt = build_prompt(
            product_name=product_name,
            product_description=product_description,
            target_customer=target_customer,
            tone=tone,
            goal=goal,
            platform=platform,
            niche=niche,
            output_style=output_style,
            max_words=max_words,
        )

        try:
            with st.spinner("Generating sales content..."):
                response = client.responses.create(
                    model=model_name,
                    input=prompt
                )

            result = response.output_text
            parsed = parse_result(result)

            created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            meta = {
                "created_at": created_at,
                "product_name": product_name,
                "product_description": product_description,
                "target_customer": target_customer,
                "niche": niche,
                "tone": tone,
                "goal": goal,
                "platform": platform,
                "output_style": output_style,
                "model_name": model_name,
            }

            entry = {
                "meta": meta,
                "parsed": parsed,
                "raw_result": result
            }

            save_to_history(entry)

            st.session_state.latest_result = result
            st.session_state.latest_parsed = {"meta": meta, "parsed": parsed}
            st.session_state.history_refresh_counter += 1
            st.session_state.usage_count += 1

            st.success("Sales content generated and saved to history.")

        except Exception as e:
            st.error(f"Error: {e}")

# -----------------------------
# Output area
# -----------------------------
if st.session_state.latest_parsed:
    st.divider()
    st.subheader("📊 Generated Sales Content")

    latest_meta = st.session_state.latest_parsed["meta"]
    latest_parsed = st.session_state.latest_parsed["parsed"]

    st.caption(
        f"Product: {latest_meta['product_name']} | "
        f"Niche: {latest_meta['niche']} | "
        f"Generated at: {latest_meta['created_at']}"
    )

    tab1, tab2, tab3, tab4 = st.tabs(["🔥 Headline", "📢 Ad Copy", "💬 WhatsApp", "📧 Email"])

    with tab1:
        st.markdown("### 🔥 Headline")
        headline_text = latest_parsed["headline"] if latest_parsed["headline"] else "No headline generated."
        st.success(headline_text)

        st.download_button(
            label="⬇️ Download Headline",
            data=headline_text,
            file_name="headline.txt",
            mime="text/plain",
            key="download_headline"
        )

    with tab2:
        st.markdown("### 📢 Ad Copy")
        ad_text = latest_parsed["ad_copy"] if latest_parsed["ad_copy"] else "No ad copy generated."

        st.markdown(
            f"""
<div style="padding:16px;border-radius:12px;background-color:#1f2937;">
{ad_text}
</div>
""",
            unsafe_allow_html=True
        )

        st.download_button(
            label="⬇️ Download Ad Copy",
            data=ad_text,
            file_name="ad_copy.txt",
            mime="text/plain",
            key="download_ad"
        )

    with tab3:
        st.markdown("### 💬 WhatsApp Message")
        wa_text = latest_parsed["whatsapp"] if latest_parsed["whatsapp"] else "No message generated."

        st.markdown(
            f"""
<div style="padding:16px;border-radius:12px;background-color:#1f2937;">
{wa_text}
</div>
""",
            unsafe_allow_html=True
        )

        st.download_button(
            label="⬇️ Download WhatsApp",
            data=wa_text,
            file_name="whatsapp.txt",
            mime="text/plain",
            key="download_wa"
        )

    with tab4:
        st.markdown("### 📧 Email Follow-up")
        email_text = latest_parsed["email"] if latest_parsed["email"] else "No email generated."

        st.markdown(
            f"""
<div style="padding:16px;border-radius:12px;background-color:#1f2937;white-space:pre-wrap;">
{email_text}
</div>
""",
            unsafe_allow_html=True
        )

        st.download_button(
            label="⬇️ Download Email",
            data=email_text,
            file_name="email.txt",
            mime="text/plain",
            key="download_email"
        )

    download_text = make_download_text(latest_parsed, latest_meta)

    st.download_button(
        label="Download Full Result as TXT",
        data=download_text,
        file_name="sales_content_full.txt",
        mime="text/plain",
        use_container_width=True
    )

    st.info("Need a private version for your business or team? Contact us for premium access.")

# -----------------------------
# Upgrade prompt after limit
# -----------------------------
if st.session_state.usage_count >= FREE_LIMIT:
    st.divider()
    st.subheader("💰 Upgrade to Pro")
    st.markdown("""
**Pro Version**
- More usage
- Better outputs
- Premium templates
- Business/team access
""")
    st.info("Interested in Pro? Contact us for access.")

# -----------------------------
# History area
# -----------------------------
st.divider()
st.subheader("🕘 Saved History")

history = load_history()

if not history:
    st.info("No saved history yet. Generate something first.")
else:
    options = [
        f"{item['meta']['created_at']} | {item['meta']['product_name']} | {item['meta']['niche']}"
        for item in history
    ]

    selected_label = st.selectbox("Choose previous result", options, index=0)
    selected_index = options.index(selected_label)
    selected_item = history[selected_index]

    selected_meta = selected_item["meta"]
    selected_parsed = selected_item["parsed"]

    st.markdown("### Previous Result Details")
    st.write(f"**Product Name:** {selected_meta['product_name']}")
    st.write(f"**Target Customer:** {selected_meta['target_customer']}")
    st.write(f"**Niche:** {selected_meta['niche']}")
    st.write(f"**Tone:** {selected_meta['tone']}")
    st.write(f"**Goal:** {selected_meta['goal']}")
    st.write(f"**Platform:** {selected_meta['platform']}")
    st.write(f"**Generated At:** {selected_meta['created_at']}")

    hist_tab1, hist_tab2, hist_tab3, hist_tab4 = st.tabs(
        ["History Headline", "History Ad Copy", "History WhatsApp", "History Email"]
    )

    with hist_tab1:
        st.text_area("Saved Headline", selected_parsed["headline"], height=100, key="hist_headline")
    with hist_tab2:
        st.text_area("Saved Ad Copy", selected_parsed["ad_copy"], height=170, key="hist_ad")
    with hist_tab3:
        st.text_area("Saved WhatsApp", selected_parsed["whatsapp"], height=170, key="hist_wa")
    with hist_tab4:
        st.text_area("Saved Email", selected_parsed["email"], height=220, key="hist_email")

# -----------------------------
# Footer
# -----------------------------
st.divider()
st.caption("Built for faster industrial sales communication. Demo version © 2026")
