# Copyright 2020-2026 The Wazo Authors  (see the AUTHORS file)
# SPDX-License-Identifier: GPL-3.0-or-later

import gzip
import json
import tempfile
import unittest
from unittest.mock import Mock

from hamcrest import assert_that, calling, equal_to, has_properties
from marshmallow.fields import Field
from wazo_test_helpers.hamcrest.raises import raises

from ..asterisk import AsteriskConfigurationList, PJSIPDoc, PJSIPDocError

VALID_BODY = {
    'endpoint': {
        '100rel': {
            'name': '100rel',
            'default': 'yes',
            'synopsis': 'Allow support for RFC3262 provisional ACK tags',
            'description': '',
            'note': '',
            'choices': {'no': '', 'required': '', 'yes': ''},
        }
    }
}


class TestPJSIPDoc(unittest.TestCase):
    def test_get_valid_file(self):
        with tempfile.NamedTemporaryFile('w+b', suffix='.gz') as f:
            f.write(gzip.compress(json.dumps(VALID_BODY).encode()))
            f.flush()

            doc = PJSIPDoc(f.name)

            result = doc.get()

            assert_that(result, equal_to(VALID_BODY))

    def test_get_no_file(self):
        with tempfile.NamedTemporaryFile('w+b', suffix='.gz') as f:
            filename = f.name

        doc = PJSIPDoc(filename)

        assert_that(
            calling(doc.get),
            raises(PJSIPDocError).matching(
                has_properties(
                    status_code=400,
                    message='failed to read PJSIP JSON documentation',
                )
            ),
        )

    def test_get_invalid_json(self):
        with tempfile.NamedTemporaryFile('w+b', suffix='.gz') as f:
            f.write(gzip.compress(b'this is not json'))
            f.flush()

            doc = PJSIPDoc(f.name)

            assert_that(
                calling(doc.get),
                raises(PJSIPDocError).matching(
                    has_properties(
                        status_code=400,
                        message='failed to read PJSIP JSON documentation',
                    )
                ),
            )

    def test_get_not_a_gzip(self):
        with tempfile.NamedTemporaryFile('w+b', suffix='.gz') as f:
            f.write(json.dumps(VALID_BODY).encode())
            f.flush()

            doc = PJSIPDoc(f.name)

            assert_that(
                calling(doc.get),
                raises(PJSIPDocError).matching(
                    has_properties(
                        status_code=400,
                        message='failed to read PJSIP JSON documentation',
                    )
                ),
            )


class TestAsteriskConfigurationList(unittest.TestCase):
    def test_get_creates_no_field(self):
        service = Mock()
        service.list.return_value = [{'key': 'a', 'value': '1'}]
        AsteriskConfigurationList(service).get()

        before = Field._creation_index
        result = AsteriskConfigurationList(service).get()

        assert_that(result, equal_to({'options': {'a': '1'}}))
        assert_that(Field._creation_index - before, equal_to(0))
