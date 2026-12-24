
import streamlit as st
import pandas as pd
import urllib.parse
import re
import io
import hashlib
from datetime import date
import qrcode

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="LeadPilot | Sales Workspace",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --------------------------------------------------
# CUSTOM UI
# --------------------------------------------------

st.markdown("""
<style>
    .stApp {
        background: #0f172a;
        color: #f8fafc;
    }
    .block-container {
        padding-top: 1.8rem;
        padding-bottom: 3rem;
        max-width: 1200px;
    }
    [data-testid="stSidebar"] {
        background: #0b0f19;
    }
    [data-testid="stSidebar"] * {
        color: #f9fafb;
    }
    .hero {
        background: linear-gradient(120deg, #1e293b, #263b63);
        padding: 28px;
        border-radius: 18px;
        color: white;
        margin-bottom: 22px;
        border: 1px solid #334155;
    }
    .hero h1 {
        color: white;
        font-size: 2.3rem;
        margin-bottom: 5px;
    }
    .hero p {
        color: #dbeafe;
        margin-bottom: 0;
    }
    .section-card {
        background: #1e293b;
        border: 1px solid #334155;
        border-radius: 14px;
        padding: 18px;
        margin-bottom: 12px;
        color: #f8fafc;
    }
    .section-card h3 {
        color: #ffffff;
    }
    .muted {
        color: #94a3b8;
        font-size: 0.9rem;
    }
    div[data-testid="stMetric"] {
        background: #1e293b;
        border: 1px solid #334155;
        padding: 15px;
        border-radius: 12px;
    }
    .stButton button, .stDownloadButton button {
        border-radius: 9px;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)

# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

if "lead_history" not in st.session_state:
    st.session_state.lead_history = []

if "single_result" not in st.session_state:
    st.session_state.single_result = None

if "bulk_results" not in st.session_state:
    st.session_state.bulk_results = []

if "processed_upload_hash" not in st.session_state:
    st.session_state.processed_upload_hash = None

# --------------------------------------------------
# HELPERS
# --------------------------------------------------

def clean_text(value):
    if pd.isna(value):
        return ""
    return str(value).strip()


def normalize_phone(phone):
    """Accept 10-digit Indian numbers or international numbers."""
    digits = re.sub(r"\D", "", str(phone))

    if len(digits) == 10:
        return "91" + digits

    if 11 <= len(digits) <= 15:
        return digits

    return ""


def whatsapp_url(phone, message):
    encoded = urllib.parse.quote(message)
    clean_phone = normalize_phone(phone)

    if clean_phone:
        return f"https://wa.me/{clean_phone}?text={encoded}"

    return f"https://wa.me/?text={encoded}"


def find_phrases(text, phrases):
    """Find whole words or complete phrases, avoiding partial matches."""
    found = []

    for phrase in phrases:
        pattern = r"(?<!\w)" + re.escape(phrase) + r"(?!\w)"
        if re.search(pattern, text):
            found.append(phrase)

    return found


# --------------------------------------------------
# LEAD INTELLIGENCE ENGINE
# --------------------------------------------------

def analyze_lead(
    name,
    phone,
    enquiry,
    business_name,
    sender_name,
    payment_input,
    tone_style
):
    enquiry = clean_text(enquiry)
    name = clean_text(name)
    phone = clean_text(phone)

    text = enquiry.lower()

    urgency_words = [
        "urgent", "today", "tomorrow", "asap",
        "immediately", "this week", "last date",
        "deadline", "starting monday", "starting tomorrow"
    ]

    pricing_words = [
        "fee", "fees", "price", "pricing", "cost",
        "discount", "payment", "emi", "installment",
        "affordable", "budget"
    ]

    buying_words = [
        "join", "enroll", "enrol", "book",
        "register", "admission", "reserve",
        "confirm my seat", "sign up", "purchase"
    ]

    information_words = [
        "syllabus", "duration", "timing",
        "demo", "brochure", "curriculum",
        "class schedule", "course details"
    ]

    urgency = find_phrases(text, urgency_words)
    pricing = find_phrases(text, pricing_words)
    buying = find_phrases(text, buying_words)
    information = find_phrases(text, information_words)

    # Intent score, not a conversion probability.
    score = (
        25
        + min(len(urgency), 2) * 20
        + min(len(pricing), 2) * 12
        + min(len(buying), 2) * 15
        + min(len(information), 2) * 5
    )

    score = min(score, 95)

    if score >= 70:
        priority = "🔥 Hot"
        action = "Contact promptly. Answer their questions and offer a clear next step."
    elif score >= 50:
        priority = "⚡ Warm"
        action = "Share relevant details and offer a short conversation."
    else:
        priority = "❄️ Cold"
        action = "Share a helpful overview and follow up later if they agree."

    signals = []

    if urgency:
        signals.append("Urgency: " + ", ".join(urgency))
    if pricing:
        signals.append("Pricing interest: " + ", ".join(pricing))
    if buying:
        signals.append("Buying intent: " + ", ".join(buying))
    if information:
        signals.append("Information request: " + ", ".join(information))

    if not signals:
        signals.append("General enquiry; no strong buying signal detected.")

    first_name = name.split()[0] if name else "there"

    payment_part = ""

    if payment_input.strip():
        value = payment_input.strip()

        if value.lower().startswith(("https://", "http://")):
            payment_part = (
                "\n\nYou can review the details or booking link here: "
                + value
            )
        elif "@" in value:
            payment_part = (
                "\n\nFor payment, you can use this UPI ID: "
                + value
            )
        else:
            payment_part = (
                "\n\nBooking/payment details: " + value
            )

    if tone_style == "Friendly & Casual":
        message = (
            f"Hey {first_name}! 👋\n\n"
            f"Thanks for reaching out to {business_name}!\n\n"
            f"I'd be happy to help you with your enquiry. "
            f"Let me know what details you need, and we can "
            f"figure out the best next step together. 😊"
            f"{payment_part}\n\n"
            f"Would you prefer the full details here on WhatsApp "
            f"or a quick call?\n\n"
            f"Cheers,\n{sender_name}"
        )
    else:
        message = (
            f"Hi {first_name},\n\n"
            f"Thank you for contacting {business_name}.\n\n"
            f"We would be happy to assist with your enquiry "
            f"and provide the relevant information."
            f"{payment_part}\n\n"
            f"Please let us know whether you would prefer "
            f"the details here or a short call.\n\n"
            f"Regards,\n{sender_name}\n{business_name}"
        )

    return {
        "name": name,
        "phone": phone,
        "enquiry": enquiry,
        "score": score,
        "priority": priority,
        "signals": " | ".join(signals),
        "action": action,
        "message": message,
        "whatsapp": whatsapp_url(phone, message)
    }


def add_to_history(result):
    item = result.copy()
    item["created_at"] = date.today().isoformat()
    st.session_state.lead_history.insert(0, item)


# --------------------------------------------------
# SIDEBAR / BUSINESS SETTINGS
# --------------------------------------------------

with st.sidebar:
    st.markdown("## 🚀 LeadPilot")
    st.caption("Your sales workspace")

    st.divider()

    st.markdown("### Business Profile")

    business_name = st.text_input(
        "Business name",
        value="Your Business"
    )

    sender_name = st.text_input(
        "Your name",
        value="Sales Team"
    )

    tone_style = st.selectbox(
        "WhatsApp message tone",
        ["Friendly & Casual", "Warm & Professional"]
    )

    payment_input = st.text_input(
        "UPI ID or payment link",
        placeholder="yourname@upi"
    )

    st.divider()

    st.markdown("### Early Access")

    early_access_price = 299

    st.metric("Early Access Price", f"₹{early_access_price}")

    st.caption(
        "Pilot offer. Payment is manually verified. "
        "Do not treat a generated QR as payment confirmation."
    )

    if payment_input and "@" in payment_input and " " not in payment_input:
        upi_uri = (
            f"upi://pay?pa={urllib.parse.quote(payment_input)}"
            f"&pn={urllib.parse.quote(business_name)}"
            f"&am={early_access_price}&cu=INR"
        )

        qr = qrcode.make(upi_uri)
        buffer = io.BytesIO()
        qr.save(buffer, format="PNG")

        st.image(
            buffer.getvalue(),
            caption="Early Access UPI QR — ₹299",
            width=180
        )

    st.caption("Configure your business details before sharing the app.")


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.markdown("""
<div class="hero">
    <h1>🚀 LeadPilot</h1>
    <p>Turn customer enquiries into better sales conversations.</p>
</div>
""", unsafe_allow_html=True)

# --------------------------------------------------
# TOP METRICS
# --------------------------------------------------

history = st.session_state.lead_history

total_leads = len(history)
hot_leads = sum("Hot" in x["priority"] for x in history)
warm_leads = sum("Warm" in x["priority"] for x in history)
cold_leads = sum("Cold" in x["priority"] for x in history)

m1, m2, m3, m4 = st.columns(4)

m1.metric("Analysed Leads", total_leads)
m2.metric("Hot Leads", hot_leads)
m3.metric("Warm Leads", warm_leads)
m4.metric("Cold Leads", cold_leads)

st.caption(
    "Metrics reflect the current browser session. "
    "Lead history is not yet stored permanently."
)

# --------------------------------------------------
# NAVIGATION
# --------------------------------------------------

tab_dashboard, tab_single, tab_bulk, tab_broadcast, tab_history, tab_demo = st.tabs([
    "🏠 Dashboard",
    "⚡ Analyse Lead",
    "📂 Bulk Upload",
    "📢 Broadcast Updates",
    "📋 Lead History",
    "🧪 Try Demo"
])

# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

with tab_dashboard:
    st.subheader("Your workspace")

    left, right = st.columns([1.4, 1])

    with left:
        st.markdown("""
        <div class="section-card">
            <h3>Understand your enquiries</h3>
            <p class="muted">
            Identify buying signals, prioritise enquiries and
            prepare personalised WhatsApp follow-ups.
            </p>
            <ul>
                <li>Lead intent scoring</li>
                <li>Buying-signal detection</li>
                <li>Recommended next action</li>
                <li>WhatsApp-ready messages</li>
                <li>CSV and Excel lead analysis</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

    with right:
        st.markdown("""
        <div class="section-card">
            <h3>Ship Night Roadmap</h3>
            <p>Coming on December 28:</p>
            <ul>
                <li>Conversion Tracker</li>
                <li>Professional PDF quotations</li>
                <li>Quotation sharing workflow</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

    st.subheader("Recent activity")

    if history:
        recent = pd.DataFrame(history[:5])
        st.dataframe(
            recent[["created_at", "name", "score", "priority", "signals"]],
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info(
            "No leads analysed in this session yet. "
            "Try the Analyse Lead tab or load the sample demo."
        )

# --------------------------------------------------
# SINGLE LEAD ANALYSIS
# --------------------------------------------------

with tab_single:
    st.subheader("Analyse a customer enquiry")
    st.caption("Enter a real enquiry to understand its buying intent.")

    with st.form("single_lead_form"):
        c1, c2 = st.columns(2)

        with c1:
            lead_name = st.text_input(
                "Customer name",
                placeholder="e.g. Arjun Kumar"
            )

        with c2:
            lead_phone = st.text_input(
                "WhatsApp number",
                placeholder="e.g. 9876543210"
            )

        enquiry_text = st.text_area(
            "Customer enquiry",
            height=130,
            placeholder=(
                "Example: I want to join the Python batch "
                "starting Monday. What is the fee?"
            )
        )

        submit_single = st.form_submit_button(
            "⚡ Analyse Enquiry",
            type="primary",
            use_container_width=True
        )

    if submit_single:
        if not enquiry_text.strip():
            st.warning("Please enter a customer enquiry.")
        else:
            result = analyze_lead(
                lead_name,
                lead_phone,
                enquiry_text,
                business_name,
                sender_name,
                payment_input,
                tone_style
            )

            st.session_state.single_result = result
            add_to_history(result)

    result = st.session_state.single_result

    if result:
        st.divider()
        st.subheader("Analysis result")

        a, b, c = st.columns(3)
        a.metric("Lead Intent Score", f"{result['score']}/100")
        b.metric("Priority", result["priority"])
        c.metric(
            "Phone validation",
            "Valid" if normalize_phone(result["phone"]) else "Check number"
        )

        st.info(
            f"**Buying signals:** {result['signals']}\n\n"
            f"**Recommended action:** {result['action']}"
        )

        st.markdown("### WhatsApp follow-up")

        edited_message = st.text_area(
            "Edit your message before sending",
            value=result["message"],
            height=210,
            key="single_message_editor"
        )

        st.link_button(
            "📲 Open WhatsApp",
            whatsapp_url(result["phone"], edited_message),
            type="primary",
            use_container_width=True
        )

        st.caption(
            "WhatsApp opens with a pre-filled message. "
            "You must review and press Send yourself."
        )

# --------------------------------------------------
# BULK UPLOAD
# --------------------------------------------------

with tab_bulk:
    st.subheader("Bulk lead analysis")
    st.caption("Analyse enquiries from CSV or Excel exports.")

    sample_df = pd.DataFrame([
        {
            "Name": "Arjun Kumar",
            "Phone": "9876543210",
            "Enquiry": "I want to join the Python batch starting Monday. What is the fee? Need urgent details."
        },
        {
            "Name": "Priya Nair",
            "Phone": "9123456789",
            "Enquiry": "Can you share the syllabus and class timings?"
        },
        {
            "Name": "Rahul S",
            "Phone": "9988776655",
            "Enquiry": "I want to enroll today. Is installment payment available?"
        }
    ])

    st.download_button(
        "⬇️ Download sample CSV",
        sample_df.to_csv(index=False).encode("utf-8"),
        file_name="leadpilot_sample_leads.csv",
        mime="text/csv"
    )

    uploaded_file = st.file_uploader(
        "Upload CSV or Excel",
        type=["csv", "xlsx"],
        key="bulk_upload"
    )

    if uploaded_file:
        try:
            file_bytes = uploaded_file.getvalue()
            upload_hash = hashlib.sha256(file_bytes).hexdigest()

            if uploaded_file.name.lower().endswith(".csv"):
                df = pd.read_csv(
                    io.BytesIO(file_bytes),
                    dtype=str,
                    keep_default_na=False
                )
            else:
                df = pd.read_excel(
                    io.BytesIO(file_bytes),
                    dtype=str,
                    keep_default_na=False
                )

            df.columns = [str(c).strip().lower() for c in df.columns]

            if not all(c in df.columns for c in ["name", "phone"]):
                st.error("Your file must contain Name and Phone columns.")
            else:
                enquiry_column = (
                    "enquiry" if "enquiry" in df.columns
                    else "message" if "message" in df.columns
                    else None
                )

                if not enquiry_column:
                    st.error("Your file must contain an Enquiry or Message column.")
                elif upload_hash != st.session_state.processed_upload_hash:

                    results = []

                    for _, row in df.iterrows():
                        result = analyze_lead(
                            row["name"],
                            row["phone"],
                            row[enquiry_column],
                            business_name,
                            sender_name,
                            payment_input,
                            tone_style
                        )
                        results.append(result)

                    results.sort(
                        key=lambda x: x["score"],
                        reverse=True
                    )

                    st.session_state.bulk_results = results
                    st.session_state.processed_upload_hash = upload_hash

                    for item in results:
                        add_to_history(item)

                results = st.session_state.bulk_results

                if results:
                    st.success(f"{len(results)} leads analysed.")

                    results_df = pd.DataFrame([
                        {
                            "Name": x["name"],
                            "Phone": x["phone"],
                            "Score": x["score"],
                            "Priority": x["priority"],
                            "Signals": x["signals"],
                            "Recommended Action": x["action"]
                        }
                        for x in results
                    ])

                    st.dataframe(
                        results_df,
                        use_container_width=True,
                        hide_index=True
                    )

                    st.download_button(
                        "⬇️ Download analysed leads",
                        results_df.to_csv(index=False).encode("utf-8"),
                        file_name="leadpilot_analysis.csv",
                        mime="text/csv"
                    )

                    st.markdown("### Individual WhatsApp follow-ups")

                    for index, item in enumerate(results):
                        with st.expander(
                            f"{item['priority']} | {item['name']} | {item['score']}/100"
                        ):
                            st.write("**Signals:**", item["signals"])
                            st.write("**Next action:**", item["action"])

                            edited = st.text_area(
                                "Message",
                                value=item["message"],
                                key=f"bulk_message_{index}"
                            )

                            st.link_button(
                                "Open WhatsApp",
                                whatsapp_url(item["phone"], edited),
                            )

        except Exception as error:
            st.error(f"Could not process this file: {error}")

# --------------------------------------------------
# BROADCAST UPDATES
# --------------------------------------------------

with tab_broadcast:
    st.subheader("📢 Broadcast Updates")
    st.caption(
        "Prepare weekly updates, new batch announcements, "
        "workshops and event invitations."
    )

    st.info(
        "Use this feature only for contacts who have agreed to receive "
        "updates. It prepares messages; it does not send bulk messages."
    )

    with st.form("broadcast_form"):
        announcement_type = st.selectbox(
            "Announcement type",
            [
                "Weekly Update",
                "New Batch Announcement",
                "Workshop / Event",
                "Offer / Special Announcement",
                "General Business Update"
            ]
        )

        announcement_title = st.text_input(
            "Announcement title",
            placeholder="e.g. New Python Weekend Batch"
        )

        announcement_details = st.text_area(
            "What do you want to announce?",
            placeholder=(
                "Example: Our new weekend Python batch is open "
                "for registration. Includes practical projects "
                "and mentor support."
            ),
            height=130
        )

        event_date = st.text_input(
            "Date / deadline (optional)",
            placeholder="e.g. Starts 5 January"
        )

        announcement_cta = st.text_input(
            "Call to action",
            value="Reply to this message if you would like more details."
        )

        broadcast_tone = st.selectbox(
            "Message tone",
            ["Friendly", "Professional", "Exciting"]
        )

        generate_broadcast = st.form_submit_button(
            "✨ Generate Announcement",
            type="primary",
            use_container_width=True
        )

    if generate_broadcast:
        if not announcement_title.strip() or not announcement_details.strip():
            st.warning("Enter an announcement title and details.")
        else:
            greeting = (
                "Hello! 👋"
                if broadcast_tone == "Friendly"
                else "Hello,"
            )

            if broadcast_tone == "Exciting":
                greeting = "🚀 Exciting update from " + business_name + "!"

            broadcast_message = (
                f"{greeting}\n\n"
                f"*{announcement_title.strip()}*\n\n"
                f"{announcement_details.strip()}"
            )

            if event_date.strip():
                broadcast_message += f"\n\n📅 {event_date.strip()}"

            broadcast_message += (
                f"\n\n{announcement_cta.strip()}"
                f"\n\nRegards,\n{sender_name}\n{business_name}"
            )

            st.session_state.broadcast_message = broadcast_message

    if "broadcast_message" in st.session_state:
        st.divider()
        st.markdown("### Your announcement")

        broadcast_edited = st.text_area(
            "Review and edit before sharing",
            value=st.session_state.broadcast_message,
            height=230,
            key="broadcast_editor"
        )

        st.link_button(
            "📲 Share through WhatsApp",
            whatsapp_url("", broadcast_edited),
            type="primary",
            use_container_width=True
        )

        st.download_button(
            "⬇️ Download announcement as text",
            data=broadcast_edited,
            file_name="leadpilot_announcement.txt",
            mime="text/plain"
        )

        st.caption(
            "WhatsApp opens its share flow. Select the intended recipients "
            "and send manually. Avoid unsolicited or repeated messages."
        )

# --------------------------------------------------
# LEAD HISTORY
# --------------------------------------------------

with tab_history:
    st.subheader("📋 Lead History")

    st.caption(
        "This history is temporary and lasts only for the current session. "
        "Permanent database storage is not included in this release."
    )

    if history:
        history_df = pd.DataFrame([
            {
                "Date": x.get("created_at", ""),
                "Name": x["name"],
                "Phone": x["phone"],
                "Score": x["score"],
                "Priority": x["priority"],
                "Signals": x["signals"]
            }
            for x in history
        ])

        st.dataframe(
            history_df,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "⬇️ Export lead history",
            history_df.to_csv(index=False).encode("utf-8"),
            file_name="leadpilot_lead_history.csv",
            mime="text/csv"
        )

        if st.button("Clear session history"):
            st.session_state.lead_history = []
            st.session_state.single_result = None
            st.session_state.bulk_results = []
            st.rerun()

    else:
        st.info("No lead history available yet.")

# --------------------------------------------------
# PUBLIC SAMPLE DEMO
# --------------------------------------------------

with tab_demo:
    st.subheader("🧪 Try LeadPilot")

    st.write(
        "Test the product using a sample customer enquiry. "
        "No API key or account is required."
    )

    if st.button("Load sample enquiry", type="primary"):
        demo_result = analyze_lead(
            "Arjun Kumar",
            "9876543210",
            (
                "Hi, I want to join the weekend Python batch "
                "starting Monday. What is the fee? "
                "I want to register today."
            ),
            business_name,
            sender_name,
            payment_input,
            tone_style
        )

        st.session_state.demo_result = demo_result

    if "demo_result" in st.session_state:
        demo = st.session_state.demo_result

        st.metric("Lead Intent Score", f"{demo['score']}/100")
        st.write("**Priority:**", demo["priority"])
        st.write("**Buying signals:**", demo["signals"])
        st.write("**Recommended action:**", demo["action"])
        st.text_area(
            "Sample WhatsApp message",
            demo["message"],
            height=180,
            key="demo_message"
        )

# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.markdown(
    "<p style='text-align:center;color:#64748b;'>"
    "LeadPilot · Turn enquiries into better sales conversations."
    "</p>",
    unsafe_allow_html=True
)
