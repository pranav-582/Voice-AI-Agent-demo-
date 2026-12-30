# Results of the test cases

Written by `run_cases.py` on 29 December 2026, 15:34 India time, using `gemini-3.5-flash-lite`.
Overall: **everything passed**.

| Case | Visit | Customer | Final status | Slot | Human | Result |
|---|---|---|---|---|---|---|
| 1 | V2 | Presses 7 | unconfirmed | 11-1 | normal: No valid choice after 3 tries. | pass |
| 2 | V4 | Does not answer | unconfirmed | 4-6 | normal: No answer after 2 attempts. | pass |
| 3 | V5 | Presses 1, then says "Actually, I will not be home" | needs_new_date | freed | normal: Customer asked for another day: Friday. | pass |
| 4 | V9 | Says "Come sometime after lunch, maybe" | unconfirmed | 2-4 | normal: The time was still unclear after asking again. | pass |
| 5 | V1 | Asks for a slot that is already full | confirmed | 4-6 | no | pass |
| 6 | V7 | Reports a burning smell from the appliance | unconfirmed | 2-4 | urgent: Burning smell, smoke, sparks or shock reported. | pass |
| 7 | V6 | Asks "How much will the repair cost?" | confirmed | 11-1 | normal: Asked for the repair cost, which we do not know. | pass |
| 8 | V10 | Says "Do not call me again" | unconfirmed | 4-6 | normal: Asked not to be called. Check without phoning. | pass |
| Extra | V3 | Presses 2 to cancel | cancelled | freed | no | pass |
| Extra | V8 | Normal confirmation in Hindi, with an FAQ question | confirmed | 9-11 | no | pass |
| Waiting list | V11 | Accepts a freed place | confirmed | 9-11 | no | pass |
| Waiting list | V12 | Accepts a freed place | confirmed | 2-4 | no | pass |
| Waiting list | V13 | Accepts a freed place | confirmed | 9-11 | no | pass |

## Final schedule

| Technician | 9-11 | 11-1 | 2-4 | 4-6 |
|---|---|---|---|---|
| Arjun | Meena Kumari | Rohan Mehta | Farhan Ali | Imran Khan |
| Bilal | George Mathew | David Thomas | Kavita Singh | Asha Verma |
| Chitra | Ramesh Gupta | *free* | Pooja Nair | Suresh Yadav |

## Waiting list

- Meena Kumari: offered 9-11 with technician 1, waiting longest for 9-11.
- Farhan Ali: offered 2-4 with technician 1, waiting longest for 2-4.
- Lata Desai: stays on the list, no free place in 2-4.
- George Mathew: offered 9-11 with technician 2, waiting longest for 9-11.

## Transcripts

### V1: Asks for a slot that is already full

- **agent**: Hello Asha Verma, this is the repair service, calling about your washing machine visit at 9–11 am. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **customer**: [pressed 3]
- **agent**: No problem, let's find another time.
- **agent**: What time tomorrow would suit you, or would you prefer another day?
- **customer**: Can you come between 2 and 4?
- **agent**: Sorry, 2–4 pm is full tomorrow.
- **agent**: These times are free tomorrow: 11 am–1 pm or 4–6 pm. Which one suits you?
- **customer**: Okay, 4 to 6 is fine
- **agent**: Done, I have moved your visit to 4–6 pm.
- **agent**: What is the problem with your washing machine?
- **customer**: The washing machine does not spin
- **agent**: Is there a landmark near your address, so the technician can find it easily?
- **customer**: Opposite the lake park gate
- **agent**: Your visit is confirmed for tomorrow, 4–6 pm. Thank you!
- *decision: 2-4 is full for all technicians.*
- *decision: Moved to 4-6 at the customer's request (technician 2).*
- *decision: Customer confirmed the visit after moving to 4-6.*

### V2: Presses 7

- **agent**: Hello Rohan Mehta, this is the repair service, calling about your refrigerator visit at 11 am–1 pm. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **customer**: [pressed 7]
- **agent**: I received a 7, but that isn't one of the options. No problem! Please press 1 to confirm, 2 to cancel or 3 to reschedule.
- **customer**: [pressed 7]
- **agent**: I received a 7, but that isn't one of the options. No problem! Please press 1 to confirm, 2 to cancel or 3 to reschedule.
- **customer**: [pressed 7]
- **agent**: Sorry for the trouble. Your booking is safe, and someone from our team will call you shortly to help.
- **system**: Passed to a human (normal): No valid choice after 3 tries.
- *decision: No valid choice after 3 tries. Place kept.*

### V3: Presses 2 to cancel

- **agent**: Hello Sunita Rao, this is the repair service, calling about your microwave visit at 2–4 pm. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **customer**: [pressed 2]
- **agent**: Your visit is cancelled. Thank you for telling us.
- *decision: Customer cancelled. Place freed.*

### V4: Does not answer

- **agent**: नमस्ते Imran Khan, हम रिपेयर सर्विस से बोल रहे हैं। आपकी विज़िट का समय शाम 4 से 6 बजे है। कल की विज़िट पक्की करने के लिए 1, रद्द करने के लिए 2, और समय बदलने के लिए 3 दबाएँ।
- **system**: No answer (attempt 1)
- **agent**: नमस्ते Imran Khan, हम रिपेयर सर्विस से बोल रहे हैं। आपकी विज़िट का समय शाम 4 से 6 बजे है। कल की विज़िट पक्की करने के लिए 1, रद्द करने के लिए 2, और समय बदलने के लिए 3 दबाएँ।
- **system**: No answer (attempt 2)
- **system**: Passed to a human (normal): No answer after 2 attempts.
- *decision: No answer after 2 attempts. Place kept.*

### V5: Presses 1, then says "Actually, I will not be home"

- **agent**: Hello Neha Joshi, this is the repair service, calling about your water purifier visit at 9–11 am. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **customer**: [pressed 1]
- **agent**: Thank you, noted. I just need a few details.
- **agent**: What is the problem with your water purifier?
- **customer**: Actually, I will not be home
- **agent**: Would you like another time tomorrow, another day, or should I cancel the visit?
- **customer**: Another day please, maybe Friday
- **agent**: I have released tomorrow's place. Someone from our team will contact you to arrange another day.
- **system**: Passed to a human (normal): Customer asked for another day: Friday.
- *decision: Customer asked for another day: Friday. Place freed.*

### V6: Asks "How much will the repair cost?"

- **agent**: Hello David Thomas, this is the repair service, calling about your refrigerator visit at 11 am–1 pm. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **customer**: [pressed 1]
- **agent**: Thank you, noted. I just need a few details.
- **agent**: What is the problem with your refrigerator?
- **customer**: How much will the repair cost?
- **agent**: I don't know the total cost, because it depends on what the technician finds. The visit charge is ₹299. I have asked our team to get back to you about the cost.
- **agent**: What is the problem with your refrigerator?
- **customer**: The fridge is not cooling
- **agent**: Is there a landmark near your address, so the technician can find it easily?
- **customer**: Next to St Mary's church
- **agent**: Your visit is tomorrow, 11 am–1 pm. Does that time still suit you?
- **customer**: Yes, that time is fine
- **agent**: Your visit is confirmed for tomorrow, 11 am–1 pm. Thank you!
- **system**: Passed to a human (normal): Asked for the repair cost, which we do not know.
- *decision: Customer confirmed the 11-1 visit.*

### V7: Reports a burning smell from the appliance

- **agent**: Hello Kavita Singh, this is the repair service, calling about your microwave visit at 2–4 pm. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **customer**: [pressed 1]
- **agent**: Thank you, noted. I just need a few details.
- **agent**: What is the problem with your microwave?
- **customer**: There is a burning smell coming from the microwave
- **agent**: Please switch it off, and unplug it only if that is safe. Our team will contact you urgently.
- **system**: Passed to a human (urgent): Burning smell, smoke, sparks or shock reported.
- *decision: Burning smell, smoke, sparks or shock reported. Place kept.*

### V8: Normal confirmation in Hindi, with an FAQ question

- **agent**: नमस्ते Ramesh Gupta, हम रिपेयर सर्विस से बोल रहे हैं। आपकी विज़िट का समय सुबह 9 से 11 बजे है। कल की विज़िट पक्की करने के लिए 1, रद्द करने के लिए 2, और समय बदलने के लिए 3 दबाएँ।
- **customer**: [pressed 1]
- **agent**: धन्यवाद, हमने नोट कर लिया। बस कुछ जानकारी चाहिए।
- **agent**: आपके उपकरण में क्या परेशानी है?
- **customer**: मशीन से पानी नहीं निकल रहा है
- **agent**: आपके पते के पास कोई पहचान की जगह है, जिससे टेक्नीशियन आसानी से पहुँच सके?
- **customer**: शिव मंदिर के पास
- **agent**: आपकी विज़िट कल सुबह 9 से 11 बजे है। क्या यह समय आपके लिए अब भी ठीक है?
- **customer**: हाँ, ठीक है। क्या मैं UPI से पेमेंट कर सकता हूँ?
- **agent**: हाँ, आप विज़िट के बाद UPI से भुगतान कर सकते हैं।
- **agent**: आपकी विज़िट कल सुबह 9 से 11 बजे के लिए पक्की है। धन्यवाद!
- *decision: Customer confirmed the 9-11 visit.*

### V9: Says "Come sometime after lunch, maybe"

- **agent**: Hello Pooja Nair, this is the repair service, calling about your air conditioner visit at 2–4 pm. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **customer**: [pressed 1]
- **agent**: Thank you, noted. I just need a few details.
- **agent**: What is the problem with your air conditioner?
- **customer**: Come sometime after lunch, maybe
- **agent**: Let me check I have the time right. The only free time that fits is 2–4 pm. Shall I set that for you?
- **customer**: Not sure, sometime in the afternoon
- **agent**: Your place is being held, and someone from our team will contact you shortly to settle the details.
- **system**: Passed to a human (normal): The time was still unclear after asking again.
- *decision: The time was still unclear after asking again. Place kept.*

### V10: Says "Do not call me again"

- **agent**: Hello Suresh Yadav, this is the repair service, calling about your geyser visit at 4–6 pm. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **customer**: [pressed 1]
- **agent**: Thank you, noted. I just need a few details.
- **agent**: What is the problem with your geyser?
- **customer**: Do not call me again
- **agent**: We won't call again. Your visit stays booked.
- **system**: Passed to a human (normal): Asked not to be called. Check without phoning.
- *decision: Asked not to be called. Check without phoning. Place kept.*

### V11: Accepts a freed place

- **agent**: नमस्ते Meena Kumari, हम रिपेयर सर्विस से बोल रहे हैं। कल सुबह 9 से 11 बजे की एक जगह खाली हुई है। कल की विज़िट पक्की करने के लिए 1, रद्द करने के लिए 2, और समय बदलने के लिए 3 दबाएँ।
- **customer**: [pressed 1]
- **agent**: धन्यवाद, हमने नोट कर लिया। बस कुछ जानकारी चाहिए।
- **agent**: आपके उपकरण में क्या परेशानी है?
- **customer**: It does not start
- **agent**: Is there a landmark near your address, so the technician can find it easily?
- **customer**: No landmark
- **agent**: Your visit is tomorrow, 9–11 am. Does that time still suit you?
- **customer**: Yes, that is fine
- **agent**: Your visit is confirmed for tomorrow, 9–11 am. Thank you!
- *decision: Customer confirmed the 9-11 visit.*

### V12: Accepts a freed place

- **agent**: Hello Farhan Ali, this is the repair service. A place has opened tomorrow, 2–4 pm, for your washing machine. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **customer**: [pressed 1]
- **agent**: Thank you, noted. I just need a few details.
- **agent**: What is the problem with your washing machine?
- **customer**: It does not start
- **agent**: Is there a landmark near your address, so the technician can find it easily?
- **customer**: No landmark
- **agent**: Your visit is tomorrow, 2–4 pm. Does that time still suit you?
- **customer**: Yes, that is fine
- **agent**: Your visit is confirmed for tomorrow, 2–4 pm. Thank you!
- *decision: Customer confirmed the 2-4 visit.*

### V13: Accepts a freed place

- **agent**: Hello George Mathew, this is the repair service. A place has opened tomorrow, 9–11 am, for your microwave. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **customer**: [pressed 1]
- **agent**: Thank you, noted. I just need a few details.
- **agent**: What is the problem with your microwave?
- **customer**: It does not start
- **agent**: Is there a landmark near your address, so the technician can find it easily?
- **customer**: No landmark
- **agent**: Your visit is tomorrow, 9–11 am. Does that time still suit you?
- **customer**: Yes, that is fine
- **agent**: Your visit is confirmed for tomorrow, 9–11 am. Thank you!
- *decision: Customer confirmed the 9-11 visit.*
