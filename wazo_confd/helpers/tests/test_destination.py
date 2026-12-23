# Copyright 2021-2026 The Wazo Authors  (see the AUTHORS file)
# SPDX-License-Identifier: GPL-3.0-or-later

from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock

from hamcrest import assert_that, equal_to, has_entries
from marshmallow import Schema
from marshmallow.fields import Field
from xivo_dao.alchemy.dialaction import Dialaction

from wazo_confd.plugins.schedule.validator import GetMohFromClosedSchedule

from ..destination import (
    DestinationField,
    GetMohFromActionArg2Resource,
    OptionalGetSkillRuleFromActionArg2Resource,
    UserDestinationSchema,
)
from .schema_helpers import import_all_schemas

import_all_schemas()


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
