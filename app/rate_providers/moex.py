"""MOEX rates scrapper."""
from decimal import Decimal, InvalidOperation

import httpx
from lxml import etree

from app import currency
from app.rates_model import RatesRub
from app.settings import app_settings

QUOTES_ENDPOINT = 'https://finance.mail.ru/currency/'

_RATE_XPATH = (
    '//span[@data-qa-detail="TickerBadge"][normalize-space(text())="{pair}"]'
    '/ancestor::div[.//span[@data-qa-detail="Rate"]][1]'
    '//span[@data-qa-detail="Rate"]/text()'
)


async def get_rates() -> RatesRub:
    """
    Return moex currency exchange rates.

    Raises:
        RuntimeError: For network or parsing errors.
    """
    async with httpx.AsyncClient(follow_redirects=True) as client:
        try:  # noqa: WPS229
            response = await client.get(
                url=QUOTES_ENDPOINT,
                headers={
                    b'User-Agent': app_settings.http_user_agent,
                },
                timeout=app_settings.http_timeout,
            )
            response.raise_for_status()
        except httpx.HTTPError as fetch_exc:
            raise RuntimeError('network error') from fetch_exc

    try:
        rates = _parse_mail_finance_rate(response.text)
    except RuntimeError as parsing_exc:
        raise RuntimeError('parsing error') from parsing_exc

    return rates


def _parse_mail_finance_rate(html_source: str) -> RatesRub:
    html_rates = etree.HTML(html_source)
    if html_rates is None:
        raise RuntimeError('empty page')

    # CZK/RUB на finance.mail.ru нет, а в боте moex-курс для кроны не показывается
    rates: dict[str, Decimal] = {currency.CZK: Decimal(0)}
    for currency_code in app_settings.supported_foreign_currencies:
        if currency_code in rates:
            continue

        try:
            raw_rate = html_rates.xpath(_RATE_XPATH.format(pair=f'{currency_code.upper()}/RUB'))[0]
        except IndexError as err:
            raise RuntimeError(f'rate not found {currency_code=}') from err

        try:
            rates[currency_code] = Decimal(raw_rate.strip().replace('\xa0', '').replace(' ', '').replace(',', '.'))
        except InvalidOperation as err:
            raise RuntimeError(f'rate corrupted {currency_code=} {raw_rate=}') from err

    return RatesRub(**rates)
