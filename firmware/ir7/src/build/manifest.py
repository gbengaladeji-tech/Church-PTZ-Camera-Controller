include("$(PORT_DIR)/boards/W55RP20_EVB_PICO/manifest.py")
freeze("../firmware", ("banna_boot.py","board4.py","engine4.py","witness.py","diverse.py","panel4.py","settings4.py",
                       "pins.py","core.py","guard.py","camera_link.py","visca_preview.py",
                       "routed_control.py","diag_volume.py","diag_config.py"))
freeze("../firmware",("profile5.py",))
freeze("../op",("edition.py",))
