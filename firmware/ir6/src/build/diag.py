include("$(PORT_DIR)/boards/W55RP20_EVB_PICO/manifest.py")
freeze("../firmware",("banna_boot.py","diag_volume.py","diag_config.py","pins.py","core.py","profile5.py","service5.py","webpage.py"))
freeze("../diag",("edition.py",))
