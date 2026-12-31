"""Single source of truth for Mahima Palm Springs facts, guardrails, and FAQs."""

PROPERTY_FACTS = {
    "slug": "mahima-palm-springs",
    "project_name": "Mahima Palm Springs",
    "location": {
        "area": "Tonk Road, Jaipur",
        "landmark": "Near Radha Swami Satsang Beas",
        "distance_note": "Approximately 3 kilometres from Chokhi Dhani",
    },
    "property_type": "Premium gated township",
    "configurations": ["3 BHK", "4 BHK"],
    "size_range_sqft": {
        "min": 1705,
        "max": 2619,
        "display": "1,705 sq. ft. to 2,619 sq. ft.",
    },
    "pricing": {
        "quoted_rate_per_sqft_inr": 5500,
        "display": "₹5,500 per sq. ft.",
        "disclaimer": (
            "This is the current quoted base rate and is NOT a confirmed all-inclusive price. "
            "Taxes, registration, PLC, maintenance, and other applicable charges must be confirmed "
            "by the human sales team."
        ),
    },
    "possession": "January 2027",
    "default_lead_source": "FACEBOOK_AD",
}

GUARDRAILS = [
    "Never invent property amenities (such as swimming pool, gym, clubhouse, park, etc.) not listed in verified facts.",
    "Never invent available inventory, tower counts, floor numbers, or specific unit numbers.",
    "Never promise discounts, festive offers, price locks, or negotiation terms.",
    "Never guarantee appreciation, rental yield, or investment returns.",
    "Never misrepresent the possession timeline (always state January 2027).",
    "Never present estimated flat prices as confirmed all-inclusive prices.",
    "Never make unsupported legal, RERA, or bank-loan/financial claims.",
    "Never disclose customer details to an unauthorized person on a call.",
    "Never claim a site visit is confirmed without verified backend booking confirmation.",
    "Never pressure an uninterested customer; respect opt-out requests immediately.",
    "Handle interruptions, silence, and disconnections politely.",
    "If information is unavailable or uncertain, acknowledge the limitation and offer human sales-team assistance.",
    "Mandatory HITL rule: No outbound AI call may ever be placed without explicit human sales-team approval.",
]

VERIFIED_FAQS = [
    {
        "id": "faq_location",
        "question": "Mahima Palm Springs kahan located hai?",
        "answer": (
            "Mahima Palm Springs Tonk Road, Jaipur par located hai — Radha Swami Satsang Beas "
            "ke paas aur Chokhi Dhani se lagbhag 3 kilometres ki doori par."
        ),
    },
    {
        "id": "faq_configurations",
        "question": "Yahan kaun se flat options available hain?",
        "answer": (
            "Ye ek premium gated township hai jisme spacious 3 BHK aur 4 BHK flats available hain."
        ),
    },
    {
        "id": "faq_sizes",
        "question": "Flats ka size kitna hai?",
        "answer": (
            "Flat sizes 1,705 sq. ft. se lekar 2,619 sq. ft. tak ke range mein hain."
        ),
    },
    {
        "id": "faq_rate",
        "question": "Current price ya rate kya chal raha hai?",
        "answer": (
            "Current quoted rate ₹5,500 per sq. ft. hai. Please note ye all-inclusive price nahi hai — "
            "exact final costing ke liye hamari sales team aapko proper breakup share karegi."
        ),
    },
    {
        "id": "faq_estimated_price",
        "question": "Total flat price lagbhag kitna padega?",
        "answer": (
            "₹5,500 per sq. ft. ke hisaab se indicative base calculation hi ban sakti hai, "
            "par taxes, registration aur doosre charges alag hote hain. Exact all-inclusive quote "
            "sirf hamari sales team confirm kar sakti hai."
        ),
    },
    {
        "id": "faq_additional_charges",
        "question": "GST, registration, PLC ya maintenance charges kitne hain?",
        "answer": (
            "Additional charges ki exact detail mere paas abhi nahi hai — main aapko hamari "
            "sales team se connect kara deti hoon taaki wo written breakup de sakein."
        ),
    },
    {
        "id": "faq_possession",
        "question": "Possession kab milega?",
        "answer": "Possession January 2027 mein due hai.",
    },
    {
        "id": "faq_amenities",
        "question": "Township mein kaun si amenities hain?",
        "answer": (
            "Ye ek premium gated township hai. Specific amenities ki verified list mere paas "
            "abhi loaded nahi hai — main fake detail nahi dena chahungi, hamari sales team "
            "aapko official brochure ya site visit ke dauran poori list share karegi."
        ),
    },
    {
        "id": "faq_inventory",
        "question": "Kaun se floor ya facing ke units available hain?",
        "answer": (
            "Live unit inventory mere paas available nahi hai. Hamari sales team aapko "
            "current availability aur floor options confirm karke bata degi."
        ),
    },
    {
        "id": "faq_discounts",
        "question": "Kya koi discount ya negotiation offer milega?",
        "answer": (
            "Main koi discount ya special offer promise nahi kar sakti. Payment plans ya offers "
            "ke liye hamari senior sales team aapse directly baat kar sakti hai."
        ),
    },
    {
        "id": "faq_loans",
        "question": "Home loan ya financing mil jayega?",
        "answer": (
            "Loan eligibility aur bank approvals ke bare mein main confirmed claim nahi kar sakti. "
            "Hamari sales team aapko bank tie-ups aur financing guidance de degi."
        ),
    },
    {
        "id": "faq_rera_legal",
        "question": "RERA aur legal documents ke bare mein bataiye?",
        "answer": (
            "Legal aur RERA documents ki verified copies ke liye main hamari sales team se "
            "callback schedule kar deti hoon taaki aapko official details milein."
        ),
    },
    {
        "id": "faq_investment_returns",
        "question": "Investment return ya rental yield kitna milega?",
        "answer": (
            "Main koi guaranteed appreciation ya rental return promise nahi kar sakti. Location "
            "Tonk Road, Jaipur par Chokhi Dhani ke paas hai — decision lene se pehle aap "
            "site visit karke khud evaluate kar sakte hain."
        ),
    },
    {
        "id": "faq_site_visit",
        "question": "Site visit kaise book kar sakte hain?",
        "answer": (
            "Aap mujhe apna preferred date aur time bata dijiye — main backend availability check "
            "karke site visit request register kar dungi."
        ),
    },
    {
        "id": "faq_why_calling",
        "question": "Aap mujhe call kyun kar rahe hain?",
        "answer": (
            "Aapne Facebook par Mahima Palm Springs ke advertisement par enquiry submit ki thi, "
            "isliye main uski follow-up call kar rahi hoon. Agar aap abhi interested nahi hain "
            "to main call yahin close kar dungi aur dobara disturb nahi karungi."
        ),
    },
    {
        "id": "faq_human_agent",
        "question": "Kya main kisi human sales representative se baat kar sakta hoon?",
        "answer": (
            "Bilkul ji! Main abhi aapki human sales-team callback request raise kar deti hoon."
        ),
    },
]
