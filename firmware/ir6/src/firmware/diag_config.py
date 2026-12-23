"""Bounded joystick calibration record in the isolated DIAG filesystem."""
import json
import os

from core import axis_value

PATH = '/banna_diag_cal.json'
SCHEMA = 1
MAX_RECORD = 256
DEFAULT = {'schema': SCHEMA, 'axes': None}


def validate(config):
    if (type(config) is not dict or set(config) != {'schema', 'axes'}
            or type(config['schema']) is not int or config['schema'] != SCHEMA):
        raise ValueError('unsupported config schema or fields')
    axes = config['axes']
    if axes is None:
        return dict(DEFAULT)
    if type(axes) is not list or len(axes) != 3:
        raise ValueError('need pan, tilt and zoom calibration')
    for axis in axes:
        if (type(axis) is not list or len(axis) != 3
                or any(type(value) is not int or not 0 <= value <= 65535 for value in axis)):
            raise ValueError('need integer low, neutral, high ADC values')
        axis_value(axis[1] / 65535, [value / 65535 for value in axis])
    return {'schema': SCHEMA, 'axes': axes}


def checksum(payload):
    value = 2166136261
    for byte in payload:
        value = ((value ^ byte) * 16777619) & 0xffffffff
    return '%08x' % value


def encode(config):
    config = validate(config)
    payload = json.dumps([config['schema'], config['axes']]).encode()
    return checksum(payload).encode() + b'\n' + payload


def decode(raw):
    if len(raw) > MAX_RECORD or raw[8:9] != b'\n':
        raise ValueError('invalid record size or header')
    payload = raw[9:]
    if raw[:8] != checksum(payload).encode():
        raise ValueError('calibration checksum mismatch')
    fields = json.loads(payload.decode())
    if type(fields) is not list or len(fields) != 2:
        raise ValueError('invalid record fields')
    return validate({'schema': fields[0], 'axes': fields[1]})


def load(path=PATH):
    try:
        with open(path, 'rb') as stream:
            return decode(stream.read(MAX_RECORD + 1)), 'VALID'
    except OSError as error:
        state = 'MISSING DEFAULTS' if error.args and error.args[0] == 2 else 'STORAGE FAULT DEFAULTS'
        return dict(DEFAULT), state
    except (ValueError, TypeError):
        return dict(DEFAULT), 'INVALID DEFAULTS'


def install(record, path=PATH, replace=os.rename):
    """Validate before changing the mounted LittleFS2. Stage on the same volume."""
    config = decode(record)
    staged = path + '.tmp'
    with open(staged, 'wb') as stream:
        if stream.write(record) != len(record):
            raise OSError('incomplete staged write')
        stream.flush()
    with open(staged, 'rb') as stream:
        if stream.read(MAX_RECORD + 1) != record:
            raise OSError('staged readback mismatch')
    if hasattr(os, 'sync'):
        os.sync()
    replace(staged, path)
    if hasattr(os, 'sync'):
        os.sync()
    if load(path) != (config, 'VALID'):
        raise OSError('active record did not verify')
    return config
