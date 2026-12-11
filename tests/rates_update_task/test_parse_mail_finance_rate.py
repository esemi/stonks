from decimal import Decimal

import pytest

from app.rate_providers.moex import _parse_mail_finance_rate


def _currency_card(pair: str, rate: str) -> str:
    return f"""
    <div class="card">
        <div class="title">
            <a href="/currency/"><div><div data-qa="CurrencyLabel">Валюта</div>
            <div><span data-qa="Text" data-qa-detail="TickerBadge">{pair}</span></div></div></a>
        </div>
        <div class="value">
            <span><span data-qa="Text" data-qa-detail="Rate">{rate}</span>
            <span data-qa="Text" data-qa-detail="Symbol">₽</span></span>
            <span data-qa="Text" data-qa-detail="Diff">-0.03%</span>
        </div>
    </div>
    """


def test_parse_mail_finance_rate_happy_path():
    cards = ''.join([
        _currency_card('EUR/USD', '1.0800'),
        _currency_card('USD/RUB', '82.7717'),
        _currency_card('EUR/RUB', '90,0556'),
        _currency_card('CNY/RUB', '12.3324'),
    ])
    html = f'<html><body>{cards}</body></html>'

    res = _parse_mail_finance_rate(html)

    assert res.usd == Decimal('82.7717')
    assert res.eur == Decimal('90.0556')
    assert res.cny == Decimal('12.3324')
    assert res.czk == Decimal(0)


def test_parse_mail_finance_rate_pair_not_found():
    html = f"<html><body>{_currency_card('USD/RUB', '82.7717')}</body></html>"

    with pytest.raises(RuntimeError, match='rate not found'):
        _parse_mail_finance_rate(html)


def test_parse_mail_finance_rate_corrupted():
    cards = ''.join([
        _currency_card('USD/RUB', 'n/a'),
        _currency_card('EUR/RUB', '90.0556'),
        _currency_card('CNY/RUB', '12.3324'),
    ])
    html = f'<html><body>{cards}</body></html>'

    with pytest.raises(RuntimeError, match='rate corrupted'):
        _parse_mail_finance_rate(html)
