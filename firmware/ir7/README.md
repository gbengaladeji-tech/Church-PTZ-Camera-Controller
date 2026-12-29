# IR8.1 source review • HOLD

Do not flash, power or attach a head. OP8.1 observes with GP15 low, rejects any permit, checks the TX state machines around every scan and cancels them on illegal output. The state check cannot prove physical driver isolation. DIAG8.1 has no motion transport and checks inhibition around ADC sampling. Use an isolated service environment only after separate approval. No new target binary is certified or supplied.

Run from firmware/ir7 in an expendable copy with assertions enabled, Python 3.12.

```sh
python -B -m unittest discover -s src/tests
python -B fault8.py
python -B experiment81.py
python -B lease8.py
python -B replay.py
python -B P5/verify_panel.py --candidate
python -B P5/test_identify.py
python -B P5/preview8.py
```

The host-only experiment requires fresh signed confirmation after departure. The model deliberately keeps polling and limits demand to zero while waiting. Thresholds of 40 to under 450 ms, a 180 ms burst and 3 ms freshness are unvalidated. A false matching confirmation still admits 48 of 60 coherent ramps, exactly like the intended control. A trip may issue a final simulated stop. There is no evidence of head deceleration or an independent stopping circuit. Real controls, reference channels and independent supervision are unavailable. No consent code or DVIP test is frozen into either target. DVIP here consumes short response fragments only. Tests include deliberate failures of the safety assumptions. See Deployment.md for unexecuted cross-build instructions. The public panel checker omits private artwork.
