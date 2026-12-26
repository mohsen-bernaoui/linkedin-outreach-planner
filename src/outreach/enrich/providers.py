"""Where profile details come from. Each returns the same small record."""
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

from ..ingest.export import url_key


class Refused(Exception):
    """Temporary: try this profile again another day."""


class Missing(Exception):
    """No public data for this profile."""


class Exhausted(Exception):
    """The free allowance is used up, or the key is not accepted."""


def clean(value):
    """Signed-out pages may hide text behind asterisks; that is not data."""
    value = str(value or '').strip()
    return '' if '***' in value else value


def record(experience, employer, job_title, headline, location, languages=()):
    current = next((e for e in experience or [] if e.get('is_current')), (experience or [{}])[0]) or {}
    return {
        'company': clean(current.get('company')) or clean(employer),
        'position': clean(current.get('title')) or clean(job_title) or clean(headline),
        'headline': clean(headline),
        'location': clean(location),
        'languages': [clean(x) for x in languages or [] if clean(x)],
    }


class ChocoData:
    """https://chocodata.com/docs — 1,000 free requests, one time. Sends the profile URL to ChocoData."""
    name = 'chocodata'
    ENDPOINT = 'https://api.chocodata.com/api/v1/linkedin/profile'
    KEY = 'CHOCODATA_API_KEY'

    def __init__(self):
        self.key = os.environ.get(self.KEY, '')
        if not self.key:
            raise Exhausted(f'Set {self.KEY} first (create a free account at chocodata.com).')

    def fetch(self, url, name=''):
        query = urllib.parse.urlencode({'api_key': self.key, 'url': url})
        try:
            with urllib.request.urlopen(f'{self.ENDPOINT}?{query}', timeout=60) as response:
                data = json.load(response)
        except urllib.error.HTTPError as exc:  # never print the request URL: it holds the key
            if exc.code in (401, 402, 403):
                raise Exhausted(f'ChocoData answered {exc.code}: the free requests are used up or the key is wrong.') from None
            if exc.code == 404:
                raise Missing('not found') from None
            raise Refused(f'ChocoData answered {exc.code}') from None
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            raise Refused(f'ChocoData request failed: {type(exc).__name__}') from None
        found = record(data.get('experience'), '', '', data.get('headline'), data.get('location'))
        # their experience list does not mark the current job, so prefer the named employer
        found['company'] = clean(data.get('current_company')) or found['company']
        return found


def from_search_result(title, snippet):
    """Company and title from a result such as "Name - Title - Company | LinkedIn"."""
    title = re.sub(r'\s*[|\-\u2013]\s*LinkedIn.*$', '', clean(title))
    parts = [p.strip(' .\u2026') for p in re.split(r'\s+[\-\u2013\u2014]\s+', title) if p.strip(' .\u2026')][1:]
    found = re.search(r'(?:Experience|Exp\u00e9rience)\s*:\s*([^\u00b7|]+)', snippet or '')
    company = clean(found.group(1)).strip(' .\u2026') if found else ''
    position = ''
    if len(parts) > 1:
        position, company = parts[0], company or parts[-1]
    elif parts:
        inside = re.search(r'(?:\s@\s?|\bat\b|\bchez\b)\s*([^|,(]+)', parts[0])
        if inside:
            position, company = parts[0], company or inside.group(1).strip()
        elif parts[0].lower() != company.lower():
            position = parts[0]
    return {'company': company, 'position': position, 'headline': position, 'location': '', 'languages': []}


class SearchProvider:
    """Reads a search engine's copy of the profile heading. LinkedIn itself is not opened.

    A result counts only if its address is exactly this person's profile.
    """
    KEY = ENDPOINT = SITE = ''

    def __init__(self):
        self.key = os.environ.get(self.KEY, '')
        if not self.key:
            raise Exhausted(f'Set {self.KEY} first (create a free account at {self.SITE}).')

    def fetch(self, url, name=''):
        slug = url_key(url).split('/')[-1]
        query = f'{name} {slug} LinkedIn'.strip()
        try:
            with urllib.request.urlopen(self.request(query), timeout=60) as response:
                data = json.load(response)
        except urllib.error.HTTPError as exc:  # never print the request: it holds the key
            if exc.code in (401, 402, 403, 429, 432, 433):
                raise Exhausted(f'{self.name} answered {exc.code}: the free allowance is used up or the key '
                                'is wrong.') from None
            raise Refused(f'{self.name} answered {exc.code}') from None
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            raise Refused(f'{self.name} request failed: {type(exc).__name__}') from None
        for link, title, snippet in self.results(data):
            if url_key(link) == url_key(url):
                found = from_search_result(title, snippet)
                if found['position'] or found['company']:
                    return found
        raise Missing('no result for this profile address')


class Tavily(SearchProvider):
    name = 'tavily'
    KEY, SITE = 'TAVILY_API_KEY', 'tavily.com'
    ENDPOINT = 'https://api.tavily.com/search'

    def request(self, query):
        body = json.dumps({'query': query, 'include_domains': ['linkedin.com'], 'max_results': 5}).encode()
        return urllib.request.Request(self.ENDPOINT, data=body, headers={
            'Authorization': f'Bearer {self.key}', 'Content-Type': 'application/json'})

    def results(self, data):
        return [(r.get('url', ''), r.get('title', ''), r.get('content', '')) for r in data.get('results') or []]


class SerpApi(SearchProvider):
    name = 'serpapi'
    KEY, SITE = 'SERPAPI_API_KEY', 'serpapi.com'
    ENDPOINT = 'https://serpapi.com/search.json'

    def request(self, query):
        return f"{self.ENDPOINT}?{urllib.parse.urlencode({'engine': 'google', 'q': query, 'api_key': self.key})}"

    def results(self, data):
        return [(r.get('link', ''), r.get('title', ''), r.get('snippet', ''))
                for r in data.get('organic_results') or []]


PROVIDERS = {p.name: p for p in (Tavily, SerpApi, ChocoData)}
