# Document AI in Production — companion repository

Companion code for the Udemy course **Document AI in Production** (Naveen Kumar Josyula).

Every hands-on lesson is checkpointed in git: check out the tag `lXX-start`
to begin a lesson where the video begins, and `lXX-finish` to see the
completed, verified state. The frozen exam — 96 Helios back-office documents
(8 types x 12; 64 golden + 32 held back) — lives in `doccommon.py` and is
frozen by SHA-256 fingerprint.

Run the validator from the repo root:

    python3 validate.py

It must end with `OVERALL: PASS`. Everything runs offline, standard library only.
