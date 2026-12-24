import streamlit as st
import pandas as pd
import urllib.parse

st.set_page_config(page_title="LeadPilot — Automated Lead Closer", page_icon="🚀", layout="centered")

def format_payment_line(payment_input):
    val = payment_input.strip()
    if not val:
        return ""
    if val.startswith("http://") or val.startswith("https://"):
        return f"\n\nYou can check out the details and grab your spot right here whenever you're ready: {val}"
    if "@" in val:
        return f"\n\nTo confirm your spot instantly, you can pay directly via UPI to: *{val}*"
    return f"\n\nYou can complete your booking/payment here: {val}"

def analyze_and_draft(name, phone, enquiry, biz_name, sender_name, payment_input, tone_style):
    text_lower = str(enquiry).lower()

    urgency_words = ["urgent", "today", "tomorrow", "monday", "this week", "asap", "immediately", "soon"]
    pricing_words = ["fee", "fees", "price", "cost", "discount", "pay", "payment", "installment", "emi"]
    action_words = ["join", "enroll", "book", "register", "batch", "slot", "seat", "start", "admission", "need", "event", "course"]
    info_words = ["details", "info", "syllabus", "duration", "timing", "demo", "brochure"]

    found_urgency = [w for w in urgency_words if w in text_lower]
    found_pricing = [w for w in pricing_words if w in text_lower]
    found_action = [w for w in action_words if w in text_lower]
    found_info = [w for w in info_words if w in text_lower]

    score = min(98, 40 + len(found_urgency)*18 + len(found_pricing)*15 + len(found_action)*14 + len(found_info)*6)

    if score >= 75:
        priority = "🔥 Hot"
        action = "Call within 5 mins & send booking/UPI details"
    elif score >= 55:
        priority = "⚡ Warm"
        action = "Send details & offer a quick 5-min call"
    else:
        priority = "❄️ Cold"
        action = "Share friendly overview & follow up in 48h"

    signals = []
    if found_urgency:
        signals.append(f"Urgency ({', '.join(found_urgency)})")
    if found_pricing:
        signals.append(f"Pricing intent ({', '.join(found_pricing)})")
    if found_action:
        signals.append(f"Ready to start ({', '.join(found_action)})")
    if found_info:
        signals.append(f"Asked for info ({', '.join(found_info)})")
    if not signals:
        signals.append("General enquiry")

    first_name = str(name).strip().split(" ")[0] if str(name).strip() and str(name).lower() != "nan" else "there"
    payment_part = format_payment_line(payment_input)

    if tone_style == "Super Friendly & Casual":
        msg = (
            f"Hey {first_name}! 👋 So glad you reached out to us at {biz_name}!\n\n"
            f"I just saw your message and would love to help you get sorted with this. "
            f"We've got a great slot coming up and I'd be happy to walk you through everything—no pressure at all! 😊"
            f"{payment_part}\n\n"
            f"Would you like me to drop the full breakdown right here on WhatsApp, or are you free for a quick 2-minute chat?\n\n"
            f"Cheers,\n{sender_name} ✨"
        )
    else:
        msg = (
            f"Hi {first_name}, hope you're having a great day! 😊 Thanks so much for getting in touch with {biz_name}.\n\n"
            f"I'd be happy to help you with your query and share the exact details you need so you can decide comfortably."
            f"{payment_part}\n\n"
            f"Let me know if you'd prefer the breakdown right here or a quick call—happy to help either way!\n\n"
            f"Warm regards,\n{sender_name} ({biz_name})"
        )

    clean_phone = "".join(filter(str.isdigit, str(phone)))
    if len(clean_phone) == 10:
        clean_phone = "91" + clean_phone
    encoded_msg = urllib.parse.quote(msg)
    base_wa = "".join(["https://", "api", ".", "whatsapp", ".", "com/send?"])
    wa_url = f"{base_wa}phone={clean_phone}&text={encoded_msg}" if clean_phone else f"{base_wa}text={encoded_msg}"

    return score, priority, ", ".join(signals), action, msg, wa_url

st.title("🚀 LeadPilot")
st.caption("Automatically score leads from your spreadsheet or CRM export and launch friendly WhatsApp follow-ups in 1 click.")

with st.sidebar:
    st.header("Your Brand Settings")
    biz_name = st.text_input("Business / Brand Name", value="Apex Academy")
    sender_name = st.text_input("Your Name", value="Kalaichelvan")
    tone_style = st.selectbox("Reply Vibe", ["Super Friendly & Casual", "Warm & Professional"])
    
    default_payment = ""
    try:
        default_payment = st.secrets.get("MY_UPI_ID", "")
    except Exception:
        default_payment = ""
        
    payment_input = st.text_input(
        "UPI ID or Payment / Booking Link (Optional)",
        value=default_payment,
        placeholder="e.g., yourname@okicici or https://rzp.io..."
    )

tab1, tab2 = st.tabs(["📂 Bulk Upload (CSV / Excel)", "⚡ Quick Single Lead"])

with tab1:
    st.write("Upload your lead sheet (Google Forms export, Meta Ads CSV, or Excel) to score and generate friendly replies automatically.")
    
    sample_df = pd.DataFrame([
        {"Name": "Arjun Kumar", "Phone": "919876543210", "Enquiry": "Hi, I want to join the weekend Python batch starting this Monday. What is the fee? Need urgent details."},
        {"Name": "Priya Nair", "Phone": "919123456789", "Enquiry": "Can you share the syllabus and class timings for the upcoming course?"},
        {"Name": "Rahul S", "Phone": "919988776655", "Enquiry": "Looking to enroll today if EMI or installment payment is available."}
    ])
    st.download_button(
        "📥 Download Sample Leads CSV (to test)",
        data=sample_df.to_csv(index=False).encode("utf-8"),
        file_name="sample_leads.csv",
        mime="text/csv"
    )

    uploaded_file = st.file_uploader("Upload CSV or Excel file (columns: Name, Phone, Enquiry)", type=["csv", "xlsx"])

    if uploaded_file is not None:
        try:
            df = pd.read_csv(uploaded_file) if uploaded_file.name.endswith(".csv") else pd.read_excel(uploaded_file)
            cols = {c.lower().strip(): c for c in df.columns}
            name_col = cols.get("name", df.columns[0])
            phone_col = cols.get("phone", df.columns[1] if len(df.columns) > 1 else df.columns[0])
            enq_col = cols.get("enquiry", cols.get("message", df.columns[-1]))

            results = []
            for _, row in df.iterrows():
                score, priority, signals, action, msg, wa_url = analyze_and_draft(
                    row[name_col], row[phone_col], row[enq_col], biz_name, sender_name, payment_input, tone_style
                )
                results.append({
                    "name": row[name_col],
                    "enquiry": row[enq_col],
                    "score": score,
                    "priority": priority,
                    "signals": signals,
                    "action": action,
                    "msg": msg,
                    "wa_url": wa_url
                })

            results.sort(key=lambda x: x["score"], reverse=True)

            st.success(f"Loaded {len(results)} leads — sorted from hottest to coldest!")
            for idx, item in enumerate(results):
                with st.expander(f"{item['priority']} ({item['score']}/100) — {item['name']} | {str(item['enquiry'])[:45]}...", expanded=(idx == 0)):
                    st.write(f"**Buying Signals:** {item['signals']}")
                    st.write(f"**Next Step:** {item['action']}")
                    st.text_area("Friendly WhatsApp Draft:", value=item['msg'], height=160, key=f"bulk_msg_{idx}")
                    st.markdown(
                        f'<a href="{item["wa_url"]}" target="_blank" rel="noopener noreferrer" '
                        f'style="display:inline-block;background-color:#25D366;color:white;padding:10px 18px;'
                        f'border-radius:8px;text-decoration:none;font-weight:bold;">📲 Open & Send in WhatsApp</a>',
                        unsafe_allow_html=True
                    )
        except Exception as e:
            st.error(f"Could not read file: {e}. Make sure it has Name, Phone, and Enquiry columns.")

with tab2:
    col1, col2 = st.columns(2)
    with col1:
        lead_name = st.text_input("Customer Name", placeholder="e.g., Arjun")
    with col2:
        lead_phone = st.text_input("WhatsApp Number", placeholder="e.g., 9876543210")

    enquiry_text = st.text_area("Customer Enquiry", height=100, placeholder="e.g., Hi, what is the fee for Monday's batch? Need urgent details.")

    if st.button("⚡ Generate Friendly Reply", type="primary", width="stretch"):
        if not enquiry_text.strip():
            st.warning("Please enter a short enquiry first.")
        else:
            score, priority, signals, action, msg, wa_url = analyze_and_draft(
                lead_name, lead_phone, enquiry_text, biz_name, sender_name, payment_input, tone_style
            )
            st.divider()
            c1, c2 = st.columns(2)
            c1.metric("Conversion Score", f"{score}/100")
            c2.metric("Priority", priority)
            st.info(f"**Signals Detected:** {signals}  \n**Recommended Step:** {action}")
            st.text_area("Friendly WhatsApp Draft (edit or copy):", value=msg, height=175)
            st.markdown(
                f'<a href="{wa_url}" target="_blank" rel="noopener noreferrer" '
                f'style="display:block;text-align:center;background-color:#25D366;color:white;padding:12px;'
                f'border-radius:8px;text-decoration:none;font-weight:bold;">📲 Open & Send in WhatsApp</a>',
                unsafe_allow_html=True
            )