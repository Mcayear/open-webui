from __future__ import annotations

from base64 import b64decode
from urllib.parse import urlsplit

import requests
from open_webui.retrieval.web.main import ImageSearchResult, SearchResult, get_filtered_results
from open_webui.retrieval.web.utils import validate_url

DEEPSEEK_SEARCH_URL = 'https://api.deepseek.com/v1/tools/search'
DEEPSEEK_MAX_IMAGE_BYTES = 32 * 1024 * 1024


def _validate_image_url(url: str) -> None:
    if not isinstance(url, str) or len(url) > 8192 or '\\' in url or any(c.isspace() for c in url):
        raise ValueError('Invalid image URL')
    try:
        parsed = urlsplit(url)
        valid = parsed.scheme in ('http', 'https') and parsed.hostname and parsed.username is None and parsed.port != 0
    except ValueError:
        valid = False
    if not valid or not validate_url(url):
        raise ValueError('Expected an HTTP(S) image URL with a host and no credentials')


def _validate_image_base64(data: str) -> None:
    # Bound the allocation before decoding. The last quartet can include padding.
    if not isinstance(data, str) or not data or len(data) > 4 * ((DEEPSEEK_MAX_IMAGE_BYTES + 2) // 3):
        raise ValueError('Expected a Base64 image of at most 32 MiB')
    try:
        size = len(b64decode(data, validate=True))
    except ValueError:
        raise ValueError('Expected standard Base64 without a data URL prefix') from None
    if size > DEEPSEEK_MAX_IMAGE_BYTES:
        raise ValueError('Image exceeds 32 MiB')


def _validate_image(image: dict | None) -> None:
    if not isinstance(image, dict) or ('url' in image) == ('base64' in image):
        raise ValueError('Provide exactly one of image.url or image.base64')
    if image.keys() - {'url', 'base64', 'region'}:
        raise ValueError('Unexpected image field')
    region = image.get('region', {})
    if not isinstance(region, dict) or region.keys() - {'x_min', 'y_min', 'x_max', 'y_max'}:
        raise ValueError('Invalid image region')
    if any(type(value) not in (int, float) or not 0 <= value <= 1 for value in region.values()):
        raise ValueError('Image region coordinates must be numbers between 0 and 1')
    for axis in ('x', 'y'):
        if region.get(f'{axis}_min', 0) >= region.get(f'{axis}_max', 1):
            raise ValueError('Image region must have positive width and height')

    if 'url' in image:
        _validate_image_url(image['url'])
    else:
        _validate_image_base64(image['base64'])


def _search_result(result: dict, search_type: str) -> SearchResult:
    snippet = result.get('summary') or result.get('snippet') or result.get('content')
    if isinstance(snippet, list):
        # Image searches interleave text and images in document order.
        snippet = '\n'.join(part.get('text') or part.get('img_alt') or '' for part in snippet).strip()
    fields = {'link': result.get('url', ''), 'title': result.get('title'), 'snippet': snippet}
    if search_type == 'text':
        return SearchResult(**fields)
    image = result.get('image') or {}
    return ImageSearchResult(
        **fields,
        image={key: image[key] for key in ('originurl', 'image_alt', 'url', 'thumbnail_url') if key in image},
    )


def search_deepseek(
    api_key: str,
    query: str | None,
    count: int,
    filter_list: list[str] | None = None,
    *,
    search_type: str = 'text',
    image: dict | None = None,
) -> list[SearchResult]:
    """Search web pages or images with DeepSeek's Search API."""

    request_count = max(1, min(int(count or 1), 50))
    payload = {'count': request_count, 'need_content': True}
    if search_type not in ('text', 'text_to_image', 'image_to_image'):
        raise ValueError('Unsupported DeepSeek search type')
    if search_type != 'text':
        payload['type'] = search_type
    if query is not None or search_type != 'image_to_image':
        if not isinstance(query, str) or len(query) > 10000 or not query.strip():
            raise ValueError('Expected a nonblank query of at most 10000 characters')
        payload['query'] = query
    if search_type == 'image_to_image':
        _validate_image(image)
        payload['image'] = image
    elif image is not None:
        raise ValueError('Only image_to_image accepts an image')

    response = requests.post(
        DEEPSEEK_SEARCH_URL,
        headers={
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json',
        },
        json=payload,
        timeout=30,
    )
    response.raise_for_status()

    results = response.json().get('results', [])
    if filter_list:
        results = get_filtered_results(results, filter_list)

    return [_search_result(result, search_type) for result in results[:request_count]]
