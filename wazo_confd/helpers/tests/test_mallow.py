# Copyright 2016-2026 The Wazo Authors  (see the AUTHORS file)
# SPDX-License-Identifier: GPL-3.0-or-later

import unittest

from hamcrest import assert_that, calling, equal_to, raises
from marshmallow import ValidationError, fields

from wazo_confd.helpers.mallow import (
    AsteriskLine,
    AsteriskSection,
    BaseSchema,
    Nested,
    StrictBoolean,
)


class _ChildSchema(BaseSchema):
    name = fields.String()


class _ParentSchema(BaseSchema):
    id = fields.Integer()
    child = Nested(_ChildSchema)


# DELETE ME WHEN marshmallow>=3.20, with the fields.Inferred.__init__ patch
class TestInferredField(unittest.TestCase):
    def test_schema_creation_does_not_modify_the_field_class(self):
        before = fields.Field._creation_index

        _ParentSchema().dump({'id': 1, 'child': {'name': 'a'}})

        assert_that(fields.Field._creation_index, equal_to(before))

    def test_undeclared_fields_are_still_inferred(self):
        class InferredSchema(BaseSchema):
            class Meta:
                fields = ('number', 'text')

        schema = InferredSchema()

        result = schema.dump({'number': 1, 'text': 'a'})

        assert_that(dict(result), equal_to({'number': 1, 'text': 'a'}))
        number, text = schema.fields['number'], schema.fields['text']
        assert_that(number._field_cache is text._field_cache, equal_to(False))


class TestStrictBolean(unittest.TestCase):
    def test_that_strict_boolean_raise_error(self):
        strict = StrictBoolean()._deserialize
        self.assertRaises(ValidationError, strict, '1', None, None)

    def test_that_strict_boolean_pass(self):
        strict = StrictBoolean()._deserialize
        self.assertEqual(strict(True, None, None), True)


class TestAsteriskSection(unittest.TestCase):
    def setUp(self):
        self.validator = AsteriskSection()

    def test_valid_section_names(self):
        values = ['default', 'abc-def_013.Z']
        for value in values:
            assert_that(self.validator(value), equal_to(value))

    def test_invalid_section_names(self):
        values = [
            '',
            'a' * 80,
            'foo bar',
            'foo;',
            'foo\nbar',
            'foo\n#exec /bin/rm -rf /',
            'foo]',
            '[foo',
            'general',
        ]
        for value in values:
            assert_that(
                calling(self.validator).with_args(value), raises(ValidationError)
            )


class TestAsteriskLine(unittest.TestCase):
    def setUp(self):
        self.validator = AsteriskLine()

    def test_control_characters_are_refused(self):
        for char in ['\n', '\r', '\t', '\x00', '\x1b', '\x7f', '\x85', '\x9f']:
            for value in [f'Sales{char}desk', f'Sales{char}']:
                assert_that(
                    calling(self.validator).with_args(value), raises(ValidationError)
                )

    def test_letters_of_any_script_are_accepted(self):
        values = ['', 'Support Queue', 'Service après-vente', '客服', 'tt-monkeys']
        for value in values:
            assert_that(self.validator(value), equal_to(value))
