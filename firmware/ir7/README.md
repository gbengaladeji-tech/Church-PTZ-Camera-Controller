# IR9 • reviewed software only • HOLD

Run python -B scenarios9.py after experiment81.py. This consumes a saved decision from each vector. The model in src/firmware/interlock9.py is deliberately excluded from both frozen manifests. No physical switches, monitor, head stop or position sensor are installed by software. Both welds or shared false travel remain dangerous. Clock and feedback are idealized. No pass permits a build release.

The observer also checks port order, ADC and 48-bit word shape before a tick. Open web/index.html locally and select Try simulated inputs. The v5 record stays unchanged. Names are browser labels stored in the exported IR9 backup only. Reload exits demo. With Playwright available, set CHROME to a local Chromium executable and run node test_ui9.cjs for the disconnected browser checks.

# IR9 source review • HOLD

Do not flash, power or attach a head. OP9 observes with GP15 low, rejects any permit, checks the TX state machines around every scan and cancels them on illegal output. The state check cannot prove physical driver isolation. DIAG9 has no motion transport and checks inhibition around ADC sampling. Use an isolated service environment only after separate approval. No new target binary is certified or supplied.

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
