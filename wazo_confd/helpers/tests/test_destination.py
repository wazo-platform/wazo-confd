# Copyright 2021-2026 The Wazo Authors  (see the AUTHORS file)
# SPDX-License-Identifier: GPL-3.0-or-later

from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock

from hamcrest import assert_that, calling, equal_to, has_entries, has_property, raises
from marshmallow import Schema
from marshmallow.fields import Field
from werkzeug.exceptions import BadRequest
from xivo_dao.alchemy.dialaction import Dialaction
from xivo_dao.helpers.exception import InputError, NotFoundError

from wazo_confd.helpers.mallow import BaseSchema
from wazo_confd.plugins.schedule.validator import GetMohFromClosedSchedule

from ..destination import (
    DestinationField,
    GetMohFromActionArg2Resource,
    OptionalGetSkillRuleFromActionArg2Resource,
    UserDestinationSchema,
)
from .schema_helpers import import_all_schemas

import_all_schemas()

MOH_UUID = '53ff7e19-1872-4547-9bb7-bd00a20f840f'


class TestUserDestinationSchema(TestCase):
    def setUp(self):
        self.schema = UserDestinationSchema()

    def test_actionarg2_serialisation(self):
        moh_uuid = '53ff7e19-1872-4547-9bb7-bd00a20f840f'
        base_body = {'type': 'user', 'user_id': 42}
        samples: list[tuple[dict, str]] = [
            ({}, ''),
            ({'moh_uuid': moh_uuid}, ';{}'.format(moh_uuid)),
            ({'ring_time': 0}, '0.0'),
            ({'ring_time': 42, 'moh_uuid': moh_uuid}, '42.0;{}'.format(moh_uuid)),
        ]
        for extra_args, expected in samples:
            body = dict(**base_body, **extra_args)
            result = self.schema.load(body)
            assert_that(result, has_entries(actionarg2=expected))


class TestDestinationField(TestCase):
    class DestinationSchema(Schema):
        destination = DestinationField(required=True)

    DESTINATIONS = [
        ({'type': 'user', 'user_id': 42}, Dialaction(action='user', actionarg1='42')),
        ({'type': 'hangup', 'cause': 'busy'}, Dialaction(action='endcall:busy')),
        (
            {'type': 'application', 'application': 'disa', 'pin': '1', 'context': 'c'},
            Dialaction(action='application:disa', actionarg1='1'),
        ),
    ]

    def use_every_destination(self, schema):
        for body, model in self.DESTINATIONS:
            schema.load({'destination': body})
            schema.dump({'destination': model})

    def test_using_a_destination_again_creates_no_field(self):
        schema = self.DestinationSchema()
        self.use_every_destination(schema)

        before = Field._creation_index
        self.use_every_destination(schema)

        assert_that(Field._creation_index - before, equal_to(0))


class TestDestinationValidators(TestCase):
    def test_validating_again_creates_no_field(self):
        user = Dialaction(action='user', actionarg1='42', actionarg2=';')
        queue = Dialaction(action='queue', actionarg1='42', actionarg2='')
        validations = [
            (GetMohFromActionArg2Resource(Mock()), user),
            (OptionalGetSkillRuleFromActionArg2Resource(Mock()), queue),
            (
                GetMohFromClosedSchedule(Mock()),
                SimpleNamespace(
                    type='user',
                    fallback_actionid=42,
                    fallback_actionargs='',
                    user=None,
                ),
            ),
        ]
        for validator, model in validations:
            validator.validate(model)

        before = Field._creation_index
        for validator, model in validations:
            validator.validate(model)

        assert_that(Field._creation_index - before, equal_to(0))


class TestDestinationFieldInResourceSchema(TestCase):
    class ResourceSchema(BaseSchema):
        destination = DestinationField(required=True)
        fallback = DestinationField(attribute='noanswer', allow_none=True)

    def setUp(self):
        self.schema = self.ResourceSchema()

    def test_error_of_specific_schema_is_a_400_with_the_field_path(self):
        samples = [
            (
                {'destination': {'type': 'user', 'user_id': 'string'}},
                {'destination': {'user_id': ['Not a valid integer.']}},
            ),
            (
                {'destination': {'type': 'none'}, 'fallback': {'type': 'hangup'}},
                {'fallback': {'cause': ['Missing data for required field.']}},
            ),
        ]
        for body, message in samples:
            with self.subTest(body=body):
                assert_that(
                    calling(self.schema.load).with_args(body),
                    raises(
                        BadRequest, matching=has_property('data', {'message': message})
                    ),
                )


class TestDestinationFieldDump(TestCase):
    class DestinationSchema(Schema):
        destination = DestinationField(required=True)

    def test_dump_unknown_action(self):
        schema = self.DestinationSchema()
        for action in ('bogus', 'application:bogus', 'endcall:bogus'):
            with self.subTest(action=action):
                assert_that(
                    calling(schema.dump).with_args(
                        {'destination': Dialaction(action=action)}
                    ),
                    raises(KeyError),
                )


class TestDestinationValidatorsLookup(TestCase):
    def setUp(self):
        self.dao_get = Mock()

    def test_moh_is_looked_up(self):
        samples = [
            Dialaction(action='user', actionarg1='7', actionarg2=f';{MOH_UUID}'),
            Dialaction(action='user', actionarg1='7', actionarg2=f'2.0;{MOH_UUID}'),
        ]
        for model in samples:
            with self.subTest(actionarg2=model.actionarg2):
                self.dao_get.reset_mock()
                GetMohFromActionArg2Resource(self.dao_get).validate(model)
                self.dao_get.assert_called_once_with(MOH_UUID)

    def test_skill_rule_is_looked_up(self):
        samples = ['6;', '0.9;6;', '6;{"var1": "value1"}', '0.9;6;{"var1": "value1"}']
        for actionarg2 in samples:
            with self.subTest(actionarg2=actionarg2):
                self.dao_get.reset_mock()
                model = Dialaction(
                    action='queue', actionarg1='5', actionarg2=actionarg2
                )
                OptionalGetSkillRuleFromActionArg2Resource(self.dao_get).validate(model)
                self.dao_get.assert_called_once_with(6)

    def test_no_skill_rule_is_not_looked_up(self):
        for actionarg2 in (None, '', '0.9'):
            with self.subTest(actionarg2=actionarg2):
                model = Dialaction(
                    action='queue', actionarg1='5', actionarg2=actionarg2
                )
                OptionalGetSkillRuleFromActionArg2Resource(self.dao_get).validate(model)
                self.dao_get.assert_not_called()

    def test_unknown_skill_rule(self):
        self.dao_get.side_effect = NotFoundError()
        model = Dialaction(action='queue', actionarg1='5', actionarg2='6;')
        validator = OptionalGetSkillRuleFromActionArg2Resource(self.dao_get)

        assert_that(
            calling(validator.validate).with_args(model),
            raises(
                InputError, pattern=r"SkillRule was not found \('skill_rule_id': 6\)"
            ),
        )
