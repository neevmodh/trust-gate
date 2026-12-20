# REVIEW: Trust Gate video (renders/trust-gate-video.mp4)

2:29.5, 1920x1080, 30 fps, H.264 + AAC. Storyline A, "The wrong birth year" (STORYLINES.md); B "Two piles" and
C "The back-office inbox" were not built.

Creative calls
- Medium: back-office paper and rubber stamps. Status colours appear only as stamps; red only marks a wrong value.
- Every page, value and number is real: test-kyc_form-0001 (blur3/clean), test-gst_invoice-0042 (clean, crop3 shown
  by clipping the clean page by the same 15%), CORD cord-0037, Patram's cached outputs, results from README.md.
- Voice: Kokoro hf_alpha (local, free), speed 1.05; "Patram" respelled "Paatram" for pronunciation.
  HeyGen voices were refused on the free HyperFrames plan.
- Music: HeyGen catalog track, looped with 1.5 s crossfades to 149.5 s, at 0.12 under the voice.
- SFX (Openverse): rubber stamp on every status, whoosh/swoosh on cuts, pop/tick on reveals, one riser into the sort.

Measured: `hyperframes check` passes (0 errors). Render: -13.1 LUFS integrated, -1.0 dBTP, no clipping.
Voice normalised to -16 LUFS / -2 dBTP before the mix. Looked at: review sheets, payoff frames.
Not checked by ear: nobody listened to the mix or the voice; pronunciation was judged by Whisper transcripts.

Kept warnings: #hk-read is 28 px scaled by the camera to ~26 px for 0.5 s; #hn-zero / #hn-both held ~1.7 s
(the narration moves on); #iv-paper img overflows its clip on purpose (the crop).

Weakest shot: checks (41-60 s) relies on labels on small gates; with more time, show each check's real example
(a failing Aadhaar checksum, the planted "Old GSTIN" line) inside its gate.

Credits to publish with the video: assets/sfx/CREDITS.md (InspectorJ "Pop", CC BY 4.0) and CORD-v2 (CC BY 4.0).
