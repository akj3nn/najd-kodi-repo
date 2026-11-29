# -*- coding: utf-8 -*-
"""Validated, atomic file writes. Nothing is written unless the new content parses."""
import io
import json
import os
import xml.etree.ElementTree as ET


class ValidationError(Exception):
    pass


def read_text(path):
    with io.open(path, 'r', encoding='utf-8-sig') as f:
        return f.read()


def read_json(path):
    """(data, error). data is None when the file is missing or broken."""
    if not os.path.isfile(path):
        return None, 'missing'
    try:
        return json.loads(read_text(path)), None
    except (ValueError, UnicodeDecodeError) as exc:
        return None, str(exc)


def check_xml(path):
    """None when the XML file parses, otherwise the parser message."""
    try:
        ET.parse(path)
        return None
    except ET.ParseError as exc:
        return str(exc)
    except (IOError, OSError) as exc:
        return str(exc)


def validate_json_text(text):
    try:
        json.loads(text)
    except ValueError as exc:
        raise ValidationError('JSON: %s' % exc)


def validate_xml_text(text):
    try:
        ET.fromstring(text.encode('utf-8'))
    except ET.ParseError as exc:
        raise ValidationError('XML: %s' % exc)


def atomic_write(path, text, validator=None):
    """Validate `text`, write it to a temp file next to `path`, re-read it, then swap it in."""
    if validator:
        validator(text)
    folder = os.path.dirname(path)
    if folder and not os.path.isdir(folder):
        os.makedirs(folder)
    tmp = path + '.najd-tmp'
    with io.open(tmp, 'w', encoding='utf-8') as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    if read_text(tmp) != text:
        os.remove(tmp)
        raise ValidationError('write verification failed: %s' % path)
    os.replace(tmp, path)


def write_json(path, data):
    text = json.dumps(data, ensure_ascii=False, indent=4)
    atomic_write(path, text, validate_json_text)
