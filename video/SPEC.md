# SPEC: Trust Gate, "The wrong birth year"

GOAL:    a judge understands in one viewing that Trust Gate keeps Patram's confident wrong answers
         out of "accept" (68 -> 4 on 1,423 fields) and trusts the honesty of the numbers.
OUTPUT:  HyperFrames, 1920 x 1080, 30 fps
TIME:    149.45 s x 30 = 4,484 frames; narrated (Kokoro hf_alpha, light female, Indian English, speed 1.05);
         music bed looped from catalog track at 0.12 under voice.
LOOK:    medium = back-office paper and rubber stamps.
         ground #E7E4DD (desk laminate) flat, 2% noise; paper #FFFFFF with shadow 0 18px 40px rgba(0,0,0,.18);
         ink #16181D; muted ink #5B5F66.
         stamps are the only colour: ACCEPT #1E7F43, REVIEW #C46A00, ABSTAIN #5F6368; error red #C62828
         (red only for a wrong value). Stamp = 6px border, uppercase Inter 900, tracking .08em, rotated -6..-9 deg,
         ink texture via 18% transparent speckle mask.
         display: Inter 900, 96-150 px, tracking -0.03em; body Inter 400/700 34-44 px. Values in JetBrains Mono 500.
OBJECTS: the real page images from the run (KYC blur3 / clean, GST invoice clean / crop3, CORD receipt),
         Patram's real JSON outputs, a bank record row, rubber stamps, gates on a conveyor (checks),
         a field grid of 1,423 squares (one per real test field).
MOTION:  enter expo.out 0.5-0.8 s; camera power2.inOut 0.9-1.4 s; exits power3.in 0.25-0.35 s.
         stamp = scale 1.6 -> 1 in 0.14 s power4.in, then settle 1 -> 1.0 with a 2 deg rotation kick, thud sfx
         peak 1 frame after contact. words 70 ms stagger blur 6 px -> 0. Nothing drifts after landing.
SHOTS:   hook 0-19.9 · page fills frame, DOB row circled red on "1990", truth tag at "1960", three prompt
           slips at "three prompts", value slides into bank record at "files it"
         title 19.9-32.8 · question set in type word by word; TRUST GATE; three stamps slam on the three words
         reads 32.8-41.3 · page centre, three real JSON slips fan out, OCR strip unrolls
         checks 41.3-59.9 · DOB field card rides a conveyor through 6 gates, each lights when named;
           sharpness gate fails
         verdict 59.9-68.0 · blurred page, stamps per row: Aadhaar ACCEPT, the rest REVIEW, DOB last
         invoice 68.0-92.9 · clean invoice, Q vs O magnified, REVIEW; crop closes in, seller block gone,
           buyer GSTIN travels into seller field, checksum tick, "1 GSTIN on page / 2 fields", REVIEW
         numbers 92.9-114.7 · 1,423 squares; 68 turn red; gate sorts: 1,194 accepted with 4 red, 229 to review;
           47.8 -> 2.8 per 1,000
         cord 114.7-122.9 · real CORD receipt, 106 -> 16 per 1,000 bars
         honest 122.9-137.7 · four real misread cards (truth vs read), injection line struck "0% attack success",
           v1 4.9 vs final 2.8 side by side
         end 137.7-149.45 · two lines, repo + demo URL, hold 3 s
BANNED:  dark void ground; glow/particles; purple-blue gradients; glass cards; serif display; mono caps labels;
         three cards in a row; KPI grid; everything fading up; titles drifting; docked logo; corner brackets.
QA:      t=7.4 circle on 1990 · 15.0 three slips · 30.5 ACCEPT stamp · 57.5 sharpness fail · 66.5 DOB REVIEW ·
         74 Q/O · 90 role check · 105 68 red · 112 4 red · 120 CORD bars · 135 v1 vs final · 147 end hold
