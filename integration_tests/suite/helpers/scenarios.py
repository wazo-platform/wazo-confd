# Copyright 2016-2026 The Wazo Authors  (see the AUTHORS file)
# SPDX-License-Identifier: GPL-3.0-or-later

import random
import re
import string
from datetime import datetime

from hamcrest import all_of, assert_that, contains_exactly, has_entries, has_items
from wazo_test_helpers import until

from . import errors as e
from .bus import BusClient
from .config import SUB_TENANT, SUB_TENANT2, TOKEN_SUB_TENANT

OVERHEAD_DB_REQUESTS = 3  # BEGIN, SELECT 1, COMMIT


def check_resource_not_found(request, resource):
    response = request()
    response.assert_match(404, e.not_found(resource=resource))


# A tenant-scoped call is `call(**kwargs)`, `kwargs` the `wazo_tenant` and
# `token` of the request.
def check_outside_tenant_not_found(call, resource, wazo_tenant):
    response = call(wazo_tenant=wazo_tenant)
    response.assert_match(404, e.not_found(resource=resource))


def check_sub_tenant_found(call, wazo_tenant, status):
    response = call(wazo_tenant=wazo_tenant)
    response.assert_status(status)


def check_wazo_tenant_not_visible_refused(call):
    response = call(token=TOKEN_SUB_TENANT, wazo_tenant=SUB_TENANT2)
    response.assert_status(401)
    response = call(token=TOKEN_SUB_TENANT, wazo_tenant=SUB_TENANT)
    assert response.status != 401


def check_missing_required_field_returns_error(request, field):
    response = request({field: None})
    response.assert_match(400, re.compile(re.escape(field)))


def check_missing_body_returns_error(url, method):
    response = url.client.request(method, str(url))
    response.assert_match(
        400,
        re.compile(
            re.escape(
                'The browser (or proxy) sent a request that this server could not understand.'
            )
        ),
    )


def check_bogus_field_returns_error(
    request, field, bogus, required_field=None, message=None
):
    message = message or field
    body = required_field if required_field else {}
    body[field] = bogus
    response = request(body)
    response.assert_match(400, re.compile(re.escape(message)))


CONTROL_CHARACTER_VALUES = ('Sales\nextra = line', 'Sales\tdesk')


def check_control_characters_refused(
    request, field, required_field=None, wrap=None, name=None
):
    # the message must be in that field's own list, which may also hold a
    # pattern error
    regex = re.compile(
        rf"(?<![\w'])'?{re.escape(name or field)}'?: "
        r"\[[^\]]*'Must not contain control characters'[^\]]*\]"
    )
    for value in CONTROL_CHARACTER_VALUES:
        body = dict(required_field or {})
        body[field] = wrap(value) if wrap else value
        response = request(body)
        response.assert_match(400, regex)


def check_option_control_characters_refused(request, field, required_field=None):
    # an option is a [key, value] pair: its errors are keyed by index 0 or 1
    check_control_characters_refused(
        request, field, required_field, wrap=lambda value: [[value, 'x']], name='0'
    )
    check_control_characters_refused(
        request, field, required_field, wrap=lambda value: [['x', value]], name='1'
    )


def check_bogus_field_returns_error_matching_regex(request, field, bogus, regex):
    response = request({field: bogus})
    response.assert_match(400, re.compile(regex))


def random_string(length):
    return ''.join(random.choice(string.ascii_lowercase) for _ in range(length))


def random_digits(length):
    return ''.join(random.choice(string.digits) for _ in range(length))


def check_event(event_name, expected_headers, url, body=None):
    expected_headers = {
        'name': event_name,
        'required_access': f'event.{event_name}',
        **expected_headers,
    }

    accumulator = BusClient.accumulator(
        headers={'name': event_name},
    )
    result = url(body) if body else url()

    assertions = all_of(
        has_items(
            has_entries(
                headers=has_entries(
                    expected_headers,
                )
            )
        )
    )

    def check_bus():
        assert_that(accumulator.accumulate(with_headers=True), assertions)

    until.assert_(check_bus, tries=5)

    return result


def search_error_checks(url):
    check_bogus_query_string_returns_error(url, 'order', 'invalid_column')
    check_bogus_query_string_returns_error(url, 'direction', 'invalid')
    check_bogus_query_string_returns_error(url, 'limit', -42)
    check_bogus_query_string_returns_error(url, 'limit', 'invalid')
    check_bogus_query_string_returns_error(url, 'offset', -42)
    check_bogus_query_string_returns_error(url, 'offset', 'invalid')


def check_bogus_query_string_returns_error(request, query_string, bogus):
    response = request(**{query_string: bogus})
    response.assert_match(400, re.compile(re.escape(query_string)))


def check_sorting(url, resource1, resource2, field, search, id_field='id'):
    response = url(search=search, order=field, direction='asc')
    assert_that(
        response.items,
        contains_exactly(
            has_entries(**{id_field: resource1[id_field]}),
            has_entries(**{id_field: resource2[id_field]}),
        ),
    )

    response = url(search=search, order=field, direction='desc')
    assert_that(
        response.items,
        contains_exactly(
            has_entries(**{id_field: resource2[id_field]}),
            has_entries(**{id_field: resource1[id_field]}),
        ),
    )


def check_offset(url, resource1, resource2, field, search, id_field='id'):
    response = url(search=search, order=field, offset=1)
    assert_that(
        response.items, contains_exactly(has_entries(**{id_field: resource2[id_field]}))
    )


def check_limit(url, resource1, resource2, field, search, id_field='id'):
    response = url(search=search, order=field, limit=1)
    assert_that(
        response.items, contains_exactly(has_entries(**{id_field: resource1[id_field]}))
    )


def check_db_requests(cls, url, nb_requests, **kwargs):
    time_start = datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%S.%fZ')
    # "REFRESH MATERIALIZED VIEW" happens at unpredictable times
    nb_logs_start = cls.count_database_logs(
        since=time_start, exclude='REFRESH MATERIALIZED VIEW'
    )
    url(**kwargs)
    nb_logs_end = cls.count_database_logs(
        since=time_start, exclude='REFRESH MATERIALIZED VIEW'
    )
    actual_count = nb_logs_end - nb_logs_start
    expected_count = OVERHEAD_DB_REQUESTS + nb_requests
    assert (
        expected_count == actual_count
    ), f'Expected: {expected_count} Count: {actual_count}\n{cls.database_logs(service_name="postgres", since=time_start)}'
