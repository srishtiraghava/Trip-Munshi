# Draft review (synthetic)

Model-judged, not a native speaker. Deterministic checks + Claude back-translation.

## a_breakdown_pa · template

> ਸਤ ਸ੍ਰੀ ਅਕਾਲ Mahajan Cold Storage ਜੀ, ਗੱਡੀ MH15JK9034 (pomegranate) Dhule ਕੋਲ brake failure ਕਰਕੇ ਰੁਕੀ ਹੋਈ ਹੈ. ਨਵਾਂ ਅੰਦਾਜ਼ਨ ਸਮਾਂ: 06 Dec 06:00 PM. ਹੋਈ ਅਸੁਵਿਧਾ ਲਈ ਅਸੀਂ ਮਾਫ਼ੀ ਚਾਹੁੰਦੇ ਹਾਂ. - Shree Sai Roadlines, Nashik

- checks: PASS
- judge: fluency 4/5, politeness 4/5, faithfulness 4/5
- back-translation: Sat Sri Akal, Mahajan Cold Storage ji. Vehicle MH15JK9034 (pomegranate) has stopped near Dhule due to brake failure. New estimated time: 06 Dec 06:00 PM. We apologize for the inconvenience caused. - Shree Sai Roadlines, Nashik
- issues: 1) The estimated time is not labeled as arrival at destination or resumption of travel, so the consignee cannot tell which one it refers to. 2) The date has no year and no time zone is given. 3) No contact person or number is provided for follow-up. 4) The apology is brief and does not say what action is being taken, such as arranging a replacement vehicle or inspecting the cargo. 5) Heavy code-mixing (English vehicle number, 'brake failure', 'Dec') is common in this register but reads slightly clipped. 6) 'Sat Sri Akal' is an acceptable greeting, but a formal business warning may prefer a plainer opening. No invented facts were found.

## a_breakdown_pa · claude

> ਸਤਿਕਾਰਯੋਗ ਮਹਾਜਨ ਕੋਲਡ ਸਟੋਰੇਜ,
ਸ਼੍ਰੀ ਸਾਈ ਰੋਡਲਾਈਨਜ਼, ਨਾਸਿਕ ਵੱਲੋਂ ਸੂਚਿਤ ਕੀਤਾ ਜਾਂਦਾ ਹੈ ਕਿ ਟਰੱਕ MH15JK9034 (ਅਨਾਰ ਦੀ ਖੇਪ) ਧੂਲੇ ਵਿਖੇ ਬ੍ਰੇਕ ਫੇਲ੍ਹ ਹੋਣ ਕਾਰਨ ਰੁਕਿਆ ਹੋਇਆ ਹੈ. ਨਵਾਂ ਅਨੁਮਾਨਿਤ ਪਹੁੰਚਣ ਦਾ ਸਮਾਂ 06 Dec, 06:00 PM ਹੈ. ਅਸੀਂ ਆਪ ਜੀ ਦੀ ਸਹੂਲਤ ਲਈ ਸੂਚਿਤ ਕਰ ਰਹੇ ਹਾਂ. ਧੰਨਵਾਦ.
ਸ਼੍ਰੀ ਸਾਈ ਰੋਡਲਾਈਨਜ਼, ਨਾਸਿਕ

- checks: PASS
- judge: fluency 4/5, politeness 3/5, faithfulness 4/5
- back-translation: Respected Mahajan Cold Storage, Shri Sai Roadlines, Nashik, informs that truck MH15JK9034 (pomegranate consignment) is stopped at Dhule due to brake failure. The new estimated arrival time is 06 Dec, 06:00 PM. We are informing you for your convenience. Thank you. Shri Sai Roadlines, Nashik
- issues: 1) No apology for the delay to a cold-storage consignee receiving perishable pomegranates. 2) 'ਨਵਾਂ' (new) implies a prior ETA, but the original ETA is never stated, so the consignee cannot see how much the delay is. 3) The date '06 Dec' has no year and no time zone. 4) No contact person or phone number for follow-up. 5) 'ਆਪ ਜੀ ਦੀ ਸਹੂਲਤ ਲਈ' ('for your convenience') is an odd frame for a delay notice that the consignee is unlikely to experience as convenient. 6) 'ਸੂਚਿਤ ਕੀਤਾ ਜਾਂਦਾ ਹੈ' and 'ਸੂਚਿਤ ਕਰ ਰਹੇ ਹਾਂ' repeat the same verb, which reads as stiff. 7) Ends with a Latin period after 'ਹੈ.' rather than the Gurmukhi full stop '।', a minor inconsistency. The translation itself is faithful; the problems are content gaps and register.

## b_shortage_hi · template

> नमस्ते Sharma Traders जी, गाड़ी MH15EF2210 में 200 किलो कमी की बात पर: लोडिंग के समय सरकारी कांटे की पर्ची (स्लिप नं. 4471) पर नेट वज़न 24850 किलो दर्ज है, पर्ची संलग्न है। कृपया एक बार अपने कांटे की दोबारा जांच करने की कृपा करें, और तब तक कटौती न करें तो हम आभारी रहेंगे। - Shree Sai Roadlines, Nashik

- checks: PASS
- judge: fluency 4/5, politeness 4/5, faithfulness 5/5
- back-translation: Namaste Sharma Traders ji, regarding the 200 kg shortage in vehicle MH15EF2210: At the time of loading, the government weighbridge slip (slip no. 4471) records a net weight of 24850 kg, and the slip is attached. Kindly re-check your weighbridge once, and we would be grateful if you do not make any deduction until then. - Shree Sai Roadlines, Nashik
- issues: 1) Stacked courtesy phrasing: 'कृपया ... कृपा करें' repeats the request marker, which reads stiff and slightly formal for WhatsApp. 2) 'सरकारी कांटा' is rendered as 'government weighbridge'; the source does not name which authority operates it, so the sender should state that clearly if the recipient might doubt it. 3) 'अपने कांटे' is ambiguous to a reader: it reads as the recipient's weighbridge, but the message does not say where the recipient's weighing happened. Otherwise no invented facts and no dropped information: vehicle number, shortage amount, slip number, net weight, attachment, and the request to hold the deduction are all present.

## b_shortage_hi · claude

> नमस्ते, शर्मा ट्रेडर्स। ट्रक MH15EF2210 के लिए आपने 200 kg कमी का दावा किया है। हमारी पर्ची संख्या 4471 में शुद्ध वज़न 24850 kg दर्ज है। इसलिए यह 200 kg का दावा स्वीकार नहीं किया जा सकता। कृपया पर्ची देखकर पुष्टि करें। धन्यवाद। – श्री साई रोडलाइन्स, नासिक

- checks: PASS
- judge: fluency 5/5, politeness 4/5, faithfulness 5/5
- back-translation: Namaste, Sharma Traders. You have claimed a shortage of 200 kg for truck MH15EF2210. Our slip number 4471 records the net weight as 24850 kg. Therefore this 200 kg claim cannot be accepted. Please check the slip and confirm. Thank you. – Shri Sai Roadlines, Nashik
- issues: 1) Whose slip is 'हमारी पर्ची' is clear only from the sign-off, not from the text; it could be read as a weighbridge or dispatch slip, and the message never names it. 2) The message does not say when the claim was made or reference a claim or invoice number, which makes it harder to act on. 3) 'स्वीकार नहीं किया जा सकता' is firm; a softer opener such as 'आपके दावे के संबंध में' or 'आपके पत्र के अनुसार' would read as more courteous. 4) No next step is stated beyond 'confirm', so it is unclear whether the sender expects the claim to be withdrawn or a joint recount to follow.

## c_detention_en · template

> Dear Deccan Infra, truck MH12RS6677 has been waiting to unload since 4 Dec 2026 08:00. Per our terms (12 free hours), the billable detention is 30 hours at INR 2400 per day, totalling INR 3000. We would be grateful if you could kindly expedite unloading. - Shree Sai Roadlines, Nashik

- checks: PASS
- judge: fluency 4/5, politeness 4/5, faithfulness 3/5
- back-translation: Dear Deccan Infra, truck MH12RS6677 has been waiting to unload since 4 Dec 2026 08:00. Per our terms (12 free hours), the billable detention is 30 hours at INR 2400 per day, totalling INR 3000. We would be grateful if you could kindly expedite unloading. - Shree Sai Roadlines, Nashik
- issues: 1) No end time or current status, so the 30 billable hours cannot be checked. Waiting started 4 Dec 08:00; with 12 free hours, billing would run from 20:00 on 4 Dec, but the message never states when billing stops. 2) No invoice number, invoice date, or payment due date, which a detention invoice normally needs. 3) 'We would be grateful if you could kindly expedite' doubles the politeness marker ('would be grateful' plus 'kindly'), which reads slightly stilted. 4) The arithmetic is consistent: 30 h at INR 2400/day = INR 100/h = INR 3000. No other problems found.

## c_detention_en · claude

> Dear Deccan Infra, regarding truck MH12RS6677, which arrived on 4 Dec 2026 at 08:00, the first 12 hours were free. Detention for 30 billable hours (1.25 days) at 2400 INR per day totals 3000 INR. Kindly arrange payment at the earliest. Regards, Shree Sai Roadlines, Nashik

- checks: PASS
- judge: fluency 4/5, politeness 4/5, faithfulness 3/5
- back-translation: Dear Deccan Infra, regarding truck MH12RS6677, which arrived on 4 Dec 2026 at 08:00, the first 12 hours were free. Detention for 30 billable hours (1.25 days) at 2400 INR per day totals 3000 INR. Kindly arrange payment at the earliest. Regards, Shree Sai Roadlines, Nashik
- issues: 1) The message is already in English, so the back-translation matches the original. 2) The 30 billable hours cannot be checked: no departure or exit time is given, so the total dwell time (12 free + 30 billable = 42 hours) is unstated and unverifiable. 3) No invoice number or reference is given, which makes the claim hard to match to records or to pay against. 4) No payment details or due date are stated, only 'at the earliest'. 5) The arithmetic is correct: 1.25 days x 2400 INR = 3000 INR. 6) 'Kindly arrange payment at the earliest' is slightly abrupt for a first request, though acceptable in Indian business English.

## d_payment_pa · template

> ਸਤ ਸ੍ਰੀ ਅਕਾਲ Patil Onion Company ਜੀ, ਟ੍ਰਿਪ T2 (MH41AK7788) ਦੀ ਬਕਾਇਆ ਰਕਮ ₹28000 18 Nov 2026 ਨੂੰ ਦੇਣੀ ਸੀ, ਹੁਣ 18 ਦਿਨ ਲੰਘ ਚੁੱਕੇ ਹਨ. ਕਿਰਪਾ ਕਰਕੇ ਭੁਗਤਾਨ ਦੀ ਤਾਰੀਖ਼ ਦੱਸਣ ਦੀ ਕਿਰਪਾਲਤਾ ਕਰੋ ਜੀ. ਧੰਨਵਾਦ. - Shree Sai Roadlines, Nashik

- checks: PASS
- judge: fluency 4/5, politeness 4/5, faithfulness 5/5
- back-translation: Sat Sri Akal, Patil Onion Company ji. The outstanding amount of ₹28,000 for trip T2 (MH41AK7788) was due on 18 Nov 2026, and now 18 days have passed. Please kindly tell us the payment date, ji. Thank you. - Shree Sai Roadlines, Nashik
- issues: 1) 'ਕਿਰਪਾਲਤਾ ਕਰੋ' is stiff and archaic; 'ਕਿਰਪਾ ਕਰਕੇ' alone, or 'ਮਿਹਰਬਾਨੀ ਕਰਕੇ', reads more naturally, and the message uses both 'ਕਿਰਪਾ ਕਰਕੇ' and 'ਕਿਰਪਾਲਤਾ' back to back, which is redundant. 2) The 'ਸਤ ਸ੍ਰੀ ਅਕਾਲ' greeting is Sikh/Punjabi and is unusual for a Nashik (Maharashtra) trucking firm, so it may be a clerk's habit or a mismatch with the sender's usual register; not an error in the text itself. 3) Punctuation is inconsistent: the period after 'ਲੰਘ ਚੁੱਕੇ ਹਨ' has no space before the next sentence and the message ends with 'ਧੰਨਵਾਦ.' without the closing 'ਜੀ' that the rest of the message uses. 4) No invented facts or dropped content; the amount, trip ID, due date, and elapsed days all match the source. The tone is polite but firm, with no accusatory wording, which is appropriate for a payment follow-up.

## d_payment_pa · claude

> ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ ਜੀ, Patil Onion Company ਜੀ. ਟ੍ਰਿੱਪ T2 (ਟਰੱਕ MH41AK7788) ਦੀ ਬਕਾਇਆ ਰਕਮ 28000 INR (ਰੁਪਏ) ਹੈ, ਜੋ 18 Nov 2026 ਤੱਕ ਦੇਣੀ ਸੀ. ਇਹ ਭੁਗਤਾਨ 18 ਦਿਨ ਤੋਂ ਬਕਾਇਆ ਹੈ. ਕਿਰਪਾ ਕਰਕੇ ਜਲਦੀ ਭੁਗਤਾਨ ਕਰ ਦਿਓ, ਧੰਨਵਾਦ. — Shree Sai Roadlines, Nashik

- checks: PASS

## e_detention_hi · template

> नमस्ते Khan Foods जी, गाड़ी MH41AK7788 4 Dec 2026 08:00 से अनलोडिंग के लिए खड़ी है। अनुबंध के अनुसार 24 घंटे फ्री के बाद 18 घंटे का डिटेंशन, ₹1500 प्रति दिन की दर से, ₹1125 बनता है। कृपया जल्द से जल्द गाड़ी खाली करवाने की कृपा करें। - Shree Sai Roadlines, Nashik

- checks: PASS
- judge: fluency 4/5, politeness 4/5, faithfulness 4/5
- back-translation: Hello Khan Foods ji, vehicle MH41AK7788 has been standing for unloading since 4 Dec 2026 08:00. As per the contract, after 24 hours of free time, 18 hours of detention at ₹1500 per day comes to ₹1125. Please arrange to have the vehicle emptied as soon as possible. - Shree Sai Roadlines, Nashik
- issues: 1) The message gives no end time or current timestamp, so the 18 detention hours cannot be verified from the message alone. Arithmetic is consistent (18/24 × ₹1500 = ₹1125). 2) No invoice number, reference, or payment due date is given for a detention invoice. 3) Terse phrasing, though natural for WhatsApp business use. 'Kripya' and 'kripa karein' keep the register polite.

## e_detention_hi · claude

> नमस्ते Khan Foods, ट्रक MH41AK7788 4 Dec 2026 को सुबह 08:00 बजे पहुँचा। पहले 24 घंटे निःशुल्क थे, शेष 18 घंटे देय हैं। दर 1500 INR प्रति दिन ÷ 24 घंटे = 62.5 INR प्रति घंटा × 18 घंटे = कुल 1125 INR डिटेंशन शुल्क बनता है। कृपया इसका भुगतान शीघ्र करें। धन्यवाद।

Shree Sai Roadlines, Nashik

- checks: PASS
- judge: fluency 4/5, politeness 4/5, faithfulness 3/5
- back-translation: Hello Khan Foods, truck MH41AK7788 arrived on 4 Dec 2026 at 08:00 AM. The first 24 hours were free, and the remaining 18 hours are payable. Rate 1500 INR per day ÷ 24 hours = 62.5 INR per hour × 18 hours = total detention charge 1125 INR. Please make the payment at the earliest. Thank you. Shree Sai Roadlines, Nashik
- issues: 1) The message never gives the departure or exit time, or the total dwell time, so the 18 billable hours cannot be verified from the message itself. 2) It does not state when the free period starts or that it runs from arrival. 3) No invoice number, reference, or bill date. 4) No payment method or bank details. 5) 'शीघ्र' (promptly) gives no concrete due date. 6) The arithmetic is correct: 1500/24 = 62.5, × 18 = 1125.
