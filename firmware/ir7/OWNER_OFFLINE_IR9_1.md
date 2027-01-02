# IR9.1 owner offline review — HOLD

Baseline: IR9 inhibit-review commit 9546683abc44501166f02bfecf4a34b7798c8722.
This is an AI-assisted host-model review, not a target firmware release, wiring manual,
plant safety case or manufacturing authorization. Original owner project remains intact.

## Read → Do → Teach
Read the scan names in `src/firmware/pins.py`, the interpretation in
`core.py`, and the independent supervisor specification in `interlock9.py`.
The offline exercise uses fictional scan words, not a connected controller.
Run `python -B commissioning9_1.py` on a workstation without attached hardware.
Open its generated HTML in a browser. Compare the results for all 28 switch names,
three encoders, synthetic ADCs and interrupted/malformed observations.
Explain why software preview is not physical motion authorization.

Read the P5 handshake parser. Compare valid, fragmented, late and invalid
synthetic responses. Explain why a matching response cannot establish panel
model, native artwork, serial electrical compatibility or actual TFT deployment.

Run `python -B -m unittest discover -s src/tests` to reproduce offline tests.
The interlock evidence helper rejects malformed pairs instead of treating
missing states as valid: in Python, all([]) is True and zip truncates unequal
inputs. Tests check all 16 modeled two-element combinations and malformed input.
The commissioning exercise observes only; it cannot grant a camera command.

## Release boundary
Never use the simulator as physical certification. Two simultaneously welded
stopping elements, common-cause failures, actual camera stop performance,
display power, native CAD clearances, exact panel identity, PCB fabrication,
assembly and real deployment remain separate unresolved gates. No target build,
flash, wiring, powered testing, purchase or external camera operation is authorized.
