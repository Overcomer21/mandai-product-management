"""Catalog sort options: the public and admin product lists accept the same four sort values and reject anything else."""
import pytest
from app.models import Product
from .conftest import token

SORTS = ['Default', 'Name', 'Price low', 'Price high']


def _seed(sessions):
    with sessions.begin() as db:
        db.add_all([
            Product(name='Zebra Mug', description='demo', category='Gifts', price=12, stock=3, is_active=True),
            Product(name='Avocado Cap', description='demo', category='Gifts', price=12, stock=3, is_active=True),
            Product(name='Lion Tote', description='demo', category='Gifts', price=35, stock=3, is_active=True),
        ])


@pytest.mark.parametrize('path', ['/api/products', '/api/admin/products'])
def test_sort_orders(test_env, path):
    client, sessions = test_env
    _seed(sessions)
    headers = token(client, 'admin@test.local', 'admin-test-secret') if 'admin' in path else {}
    rows = {}
    for sort in SORTS:
        res = client.get(path, params={'sort': sort, 'limit': 100}, headers=headers)
        assert res.status_code == 200, (sort, res.text)
        rows[sort] = [(p['name'], float(p['price']), p['id']) for p in res.json()]
    assert [r[2] for r in rows['Default']] == sorted(r[2] for r in rows['Default'])
    assert [r[0] for r in rows['Name']] == sorted(r[0] for r in rows['Name'])
    low = rows['Price low']
    assert [(r[1], r[2]) for r in low] == sorted((r[1], r[2]) for r in low)       # equal prices keep id order
    high = rows['Price high']
    assert [(-r[1], r[2]) for r in high] == sorted((-r[1], r[2]) for r in high)


@pytest.mark.parametrize('path', ['/api/products', '/api/admin/products'])
@pytest.mark.parametrize('bad', ['price', 'Name; DROP TABLE products', 'PRICE LOW', ''])
def test_unknown_sort_is_rejected(test_env, path, bad):
    client, _ = test_env
    headers = token(client, 'admin@test.local', 'admin-test-secret') if 'admin' in path else {}
    assert client.get(path, params={'sort': bad}, headers=headers).status_code == 422
