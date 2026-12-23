from machine import Pin,reset_cause
gate=Pin(15,Pin.OUT,value=0)
import diag_volume,edition
print(edition.VERSION, 'REVIEW. TX LOCK', reset_cause(),diag_volume.mount())
if edition.SERVICE:
    import service5
    print('service5.status() for inputs. service5.start() only on an isolated service link.')
else:
    import board4
    print('Offline. board4.observe() only after bench approval. Never connect live cameras.')
