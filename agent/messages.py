"""Every fixed sentence the agent says, in English and Hindi. No LLM is involved here."""

SLOT_NAMES = {
    "en": {"9-11": "9–11 am", "11-1": "11 am–1 pm", "2-4": "2–4 pm", "4-6": "4–6 pm"},
    "hi": {"9-11": "सुबह 9 से 11 बजे", "11-1": "दोपहर 11 से 1 बजे",
           "2-4": "दोपहर 2 से 4 बजे", "4-6": "शाम 4 से 6 बजे"},
}

MESSAGES = {
    # ---------- calling agent ----------
    "opening": {
        "en": "Hello {name}, this is the repair service, calling about your {appliance} visit at {slot}. "
              "Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.",
        "hi": "नमस्ते {name}, हम रिपेयर सर्विस से बोल रहे हैं। आपकी विज़िट का समय {slot} है। "
              "कल की विज़िट पक्की करने के लिए 1, रद्द करने के लिए 2, और समय बदलने के लिए 3 दबाएँ।"},
    "opening_waiting_list": {
        "en": "Hello {name}, this is the repair service. A place has opened tomorrow, {slot}, for your {appliance}. "
              "Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.",
        "hi": "नमस्ते {name}, हम रिपेयर सर्विस से बोल रहे हैं। कल {slot} की एक जगह खाली हुई है। "
              "कल की विज़िट पक्की करने के लिए 1, रद्द करने के लिए 2, और समय बदलने के लिए 3 दबाएँ।"},
    "confirm_noted": {
        "en": "Thank you, noted. I just need a few details.",
        "hi": "धन्यवाद, हमने नोट कर लिया। बस कुछ जानकारी चाहिए।"},
    "reschedule_noted": {
        "en": "No problem, let's find another time.",
        "hi": "कोई बात नहीं, दूसरा समय देख लेते हैं।"},
    "wrong_key": {
        "en": "I received a {key}, but that isn't one of the options. No problem! "
              "Please press 1 to confirm, 2 to cancel or 3 to reschedule.",
        "hi": "हमें {key} मिला, लेकिन यह विकल्पों में नहीं है। कोई बात नहीं! "
              "पक्का करने के लिए 1, रद्द करने के लिए 2, या समय बदलने के लिए 3 दबाएँ।"},
    "not_understood": {
        "en": "Sorry, I didn't catch that. Please press 1 to confirm, 2 to cancel or 3 to reschedule.",
        "hi": "माफ़ कीजिए, हम समझ नहीं पाए। पक्का करने के लिए 1, रद्द करने के लिए 2, या समय बदलने के लिए 3 दबाएँ।"},

    # ---------- detail agent ----------
    "ask_problem": {
        "en": "What is the problem with your {appliance}?",
        "hi": "आपके उपकरण में क्या परेशानी है?"},
    "ask_landmark": {
        "en": "Is there a landmark near your address, so the technician can find it easily?",
        "hi": "आपके पते के पास कोई पहचान की जगह है, जिससे टेक्नीशियन आसानी से पहुँच सके?"},
    "ask_slot": {
        "en": "Your visit is tomorrow, {slot}. Does that time still suit you?",
        "hi": "आपकी विज़िट कल {slot} है। क्या यह समय आपके लिए अब भी ठीक है?"},
    "ask_new_slot": {
        "en": "What time tomorrow would suit you, or would you prefer another day?",
        "hi": "कल कौन सा समय आपके लिए ठीक रहेगा, या आप कोई और दिन चाहते हैं?"},
    "ask_options": {
        "en": "Would you like another time tomorrow, another day, or should I cancel the visit?",
        "hi": "आप कल कोई और समय चाहेंगे, कोई और दिन, या विज़िट रद्द कर दें?"},
    "offer": {
        "en": "These times are free tomorrow: {slots}. Which one suits you?",
        "hi": "कल ये समय खाली हैं: {slots}। आपके लिए कौन सा ठीक रहेगा?"},
    "offer_one": {
        "en": "The only time I can offer tomorrow is {slots}. Shall I book that for you?",
        "hi": "कल सिर्फ़ {slots} का समय मिल सकता है। क्या यह आपके लिए तय कर दें?"},
    "clarify": {
        "en": "Let me check I have the time right. I can offer {slots}. Which one exactly?",
        "hi": "समय ठीक से समझ लेते हैं। हम {slots} दे सकते हैं। इनमें से ठीक कौन सा?"},
    "clarify_one": {
        "en": "Let me check I have the time right. The only free time that fits is {slots}. Shall I set that for you?",
        "hi": "समय ठीक से समझ लेते हैं। उसमें सिर्फ़ {slots} मिल सकता है। क्या यही तय कर दें?"},

    # ---------- FAQ ----------
    "faq_unknown": {
        "en": "I don't have the answer to that. I have asked our team to get back to you about it.",
        "hi": "इसका जवाब हमारे पास अभी नहीं है। हमने अपनी टीम से कहा है कि वे आपको इसके बारे में बताएँ।"},
    "faq_unknown_price": {
        "en": "I don't know the total cost, because it depends on what the technician finds. The visit charge is ₹299. "
              "I have asked our team to get back to you about the cost.",
        "hi": "कुल खर्च हमें अभी नहीं पता, क्योंकि यह जाँच के बाद ही तय होता है। विज़िट चार्ज ₹299 है। "
              "हमने अपनी टीम से कहा है कि वे आपको खर्च के बारे में बताएँ।"},

    # ---------- decision agent ----------
    "slot_full": {
        "en": "Sorry, {slot} is full tomorrow.",
        "hi": "माफ़ कीजिए, कल {slot} का समय भर चुका है।"},
    "nothing_free": {
        "en": "Sorry, no other time is free tomorrow.",
        "hi": "माफ़ कीजिए, कल कोई और समय खाली नहीं है।"},
    "moved": {
        "en": "Done, I have moved your visit to {slot}.",
        "hi": "हो गया, आपकी विज़िट का समय अब {slot} है।"},
    "confirmed": {
        "en": "Your visit is confirmed for tomorrow, {slot}. Thank you!",
        "hi": "आपकी विज़िट कल {slot} के लिए पक्की है। धन्यवाद!"},
    "cancelled": {
        "en": "Your visit is cancelled. Thank you for telling us.",
        "hi": "आपकी विज़िट रद्द कर दी गई है। बताने के लिए धन्यवाद।"},

    # ---------- human handoff ----------
    "human_wrong_keys": {
        "en": "Sorry for the trouble. Your booking is safe, and someone from our team will call you shortly to help.",
        "hi": "परेशानी के लिए माफ़ी। आपकी बुकिंग सुरक्षित है, और हमारी टीम से कोई जल्द ही आपको कॉल करेगा।"},
    "human_hold": {
        "en": "Your place is being held, and someone from our team will contact you shortly to settle the details.",
        "hi": "आपकी जगह सुरक्षित है। हमारी टीम से कोई जल्द ही आपसे संपर्क करके बाकी बातें तय करेगा।"},
    "human_new_date": {
        "en": "I have released tomorrow's place. Someone from our team will contact you to arrange another day.",
        "hi": "कल की जगह हमने छोड़ दी है। दूसरा दिन तय करने के लिए हमारी टीम आपसे संपर्क करेगी।"},
    "human_cancelled": {
        "en": "Your visit is cancelled. Someone from our team will follow up with you.",
        "hi": "आपकी विज़िट रद्द कर दी गई है। हमारी टीम आपसे संपर्क करेगी।"},
    "human_ai_down": {
        "en": "Sorry, I am having a technical problem. Your place is being held, and our team will follow up with you.",
        "hi": "माफ़ कीजिए, हमारे सिस्टम में तकनीकी परेशानी है। आपकी जगह सुरक्षित है, और हमारी टीम आपसे संपर्क करेगी।"},
    "danger_electrical": {
        "en": "Please switch it off, and unplug it only if that is safe. Our team will contact you urgently.",
        "hi": "कृपया उसे बंद कर दें, और प्लग तभी निकालें जब ऐसा करना सुरक्षित हो। हमारी टीम आपसे तुरंत संपर्क करेगी।"},
    "danger_gas_leak": {
        "en": "Do not touch any switch or plug. Open the windows, go outside and call 1906, the gas emergency line.",
        "hi": "किसी भी स्विच या प्लग को न छुएँ। खिड़कियाँ खोलें, बाहर जाएँ और गैस इमरजेंसी नंबर 1906 पर कॉल करें।"},
    "do_not_call": {
        "en": "We won't call again. Your visit stays booked.",
        "hi": "हम दोबारा कॉल नहीं करेंगे। आपकी विज़िट बुक रहेगी।"},
    "do_not_call_released": {
        "en": "We won't call again. Tomorrow's visit is cancelled.",
        "hi": "हम दोबारा कॉल नहीं करेंगे। कल की विज़िट रद्द कर दी गई है।"},
}


def slot_name(slot, lang):
    return SLOT_NAMES[lang][slot]


def slot_list(slots, lang):
    names = [slot_name(slot, lang) for slot in slots]
    joiner = " or " if lang == "en" else " या "
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + joiner + names[-1]


def say(state, message, **values):
    """Add a fixed message to the transcript, in the customer's language."""
    add_line(state, "agent", MESSAGES[message][state["lang"]].format(**values))


def add_line(state, role, text):
    """role is 'agent', 'customer' or 'system' (for things like 'No answer')."""
    state["transcript"].append({"role": role, "text": text})


def last_agent_line(state):
    return next((line["text"] for line in reversed(state["transcript"]) if line["role"] == "agent"), "")
