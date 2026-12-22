# Copyright 2026 The Wazo Authors  (see the AUTHORS file)
# SPDX-License-Identifier: GPL-3.0-or-later

import unittest
from unittest.mock import Mock

from flask import Flask
from hamcrest import assert_that, calling, equal_to, raises
from marshmallow import fields
from marshmallow.fields import Field
from werkzeug.exceptions import BadRequest

from wazo_confd.plugins.ivr.schema import IvrSchema

from ..mallow import BaseSchema
from ..restful import ItemResource, ListResource
from .schema_helpers import import_all_schemas

import_all_schemas()


class TestListResource(unittest.TestCase):
    def test_search_params_creates_no_field(self):
        with Flask(__name__).test_request_context('/?limit=1&search=a'):
            ListResource(Mock()).search_params()

            before = Field._creation_index
            params = ListResource(Mock()).search_params()

        assert_that(params, equal_to({'limit': 1, 'search': 'a'}))
        assert_that(Field._creation_index - before, equal_to(0))


class NameSchema(BaseSchema):
    name = fields.String()


class TestResourcesWithAGivenSchema(unittest.TestCase):
    def setUp(self):
        self.service = Mock()

    def test_list_uses_the_given_schema_and_creates_no_field(self):
        self.service.search.return_value = (1, [{'name': 'a'}])
        resource = ListResource(self.service, NameSchema())
        with Flask(__name__).test_request_context('/'):
            resource.get()

            before = Field._creation_index
            result = resource.get()

        assert_that(result, equal_to({'total': 1, 'items': [{'name': 'a'}]}))
        assert_that(Field._creation_index - before, equal_to(0))

    def test_item_uses_the_given_schema_and_creates_no_field(self):
        self.service.get.return_value = {'name': 'a'}
        resource = ItemResource(self.service, NameSchema())
        resource.get(1)

        before = Field._creation_index
        result = resource.get(1)

        assert_that(result, equal_to({'name': 'a'}))
        assert_that(Field._creation_index - before, equal_to(0))

    def test_errors_leave_no_state_in_the_given_schema(self):
        invalid = {
            'timeout': -1,
            'choices': [{'exten': 'a', 'destination': {'type': 'bogus'}}],
        }
        expected_error = load_error(IvrSchema(), invalid)
        model = Mock(timeout=1)
        self.service.get.return_value = model
        resource = ItemResource(self.service, IvrSchema())

        for _ in range(2):
            with Flask(__name__).test_request_context('/', method='PUT', json=invalid):
                assert_that(calling(resource.put).with_args(1), raises(BadRequest))
            assert_that(
                load_error(resource.get_schema(), invalid), equal_to(expected_error)
            )

        with Flask(__name__).test_request_context(
            '/', method='PUT', json={'timeout': 3}
        ):
            resource.put(1)
        self.service.edit.assert_called_once_with(model, updated_fields=['timeout'])


def load_error(schema, body):
    try:
        schema.load(body)
    except BadRequest as e:
        return e.data['message']
    raise AssertionError('no error')
