"""Regression checks for the DeepSeek web search provider."""

import sys
import unittest
from dataclasses import dataclass
from pathlib import Path
from runpy import run_path
from types import SimpleNamespace
from unittest.mock import Mock, patch


@dataclass
class SearchResult:
    link: str
    title: str | None
    snippet: str | None


@dataclass
class ImageSearchResult(SearchResult):
    image: dict[str, str | None]


# Load the whole provider without starting the backend or making network requests.
provider_path = Path(__file__).resolve().parents[1] / 'backend/open_webui/retrieval/web/deepseek.py'
requests = SimpleNamespace()
validate_url = Mock(return_value=True)
get_filtered_results = Mock(side_effect=lambda results, filters: results[:1])
with patch.dict(
    sys.modules,
    {
        'requests': requests,
        'open_webui.retrieval.web.main': SimpleNamespace(
            SearchResult=SearchResult, ImageSearchResult=ImageSearchResult, get_filtered_results=get_filtered_results
        ),
        'open_webui.retrieval.web.utils': SimpleNamespace(validate_url=validate_url),
    },
):
    search_deepseek = run_path(str(provider_path))['search_deepseek']


class DeepSeekSearchTest(unittest.TestCase):
    def setUp(self):
        requests.post = Mock()
        requests.post.return_value.json.return_value = {'results': []}
        validate_url.reset_mock(side_effect=True)
        get_filtered_results.reset_mock()

    def test_sends_deepseek_payload_and_normalizes_results(self):
        response = requests.post.return_value
        response.json.return_value = {
            'results': [
                {
                    'url': 'https://example.com/one',
                    'title': 'One',
                    'snippet': 'Short one',
                    'summary': 'Summary one',
                    'content': 'Content one',
                },
                {
                    'url': 'https://example.com/two',
                    'title': 'Two',
                    'snippet': 'Short two',
                },
            ]
        }

        results = search_deepseek('secret', 'latest news', 100, ['example.com'])

        requests.post.assert_called_once_with(
            'https://api.deepseek.com/v1/tools/search',
            headers={
                'Authorization': 'Bearer secret',
                'Content-Type': 'application/json',
            },
            json={'query': 'latest news', 'count': 50, 'need_content': True},
            timeout=30,
        )
        response.raise_for_status.assert_called_once_with()
        get_filtered_results.assert_called_once_with(response.json.return_value['results'], ['example.com'])
        self.assertEqual(results, [SearchResult('https://example.com/one', 'One', 'Summary one')])

    def test_uses_snippet_or_content_when_summary_is_missing(self):
        response = requests.post.return_value
        response.json.return_value = {
            'results': [
                {'url': 'https://example.com/one', 'title': 'One', 'snippet': 'Short one'},
                {'url': 'https://example.com/two', 'title': 'Two', 'content': 'Content two'},
            ]
        }

        results = search_deepseek('secret', 'query', 2)

        self.assertEqual(
            results,
            [
                SearchResult('https://example.com/one', 'One', 'Short one'),
                SearchResult('https://example.com/two', 'Two', 'Content two'),
            ],
        )

    def test_text_to_image_keeps_source_page_and_opaque_image_links(self):
        image = {
            'originurl': 'https://img.example.com/poster.png',
            'image_alt': '发布海报',
            'url': 'https://example.com/image/token%2F?x=a+b&sign=%3D',
            'thumbnail_url': 'https://example.com/image/thumbnail-token',
        }
        page = {
            'url': 'https://example.com/page',
            'title': 'Posters',
            'summary': 'Summary',
            'image': {**image, 'extra': {'width': 800}},
        }
        results = [page, {'url': 'https://blocked.example/'}]
        requests.post.return_value.json.return_value = {'type': 'text_to_image', 'results': results}

        matches = search_deepseek('secret', '海报', 3, ['example.com'], search_type='text_to_image')

        self.assertEqual(
            requests.post.call_args.kwargs['json'],
            {'type': 'text_to_image', 'query': '海报', 'count': 3, 'need_content': True},
        )
        get_filtered_results.assert_called_once_with(results, ['example.com'])
        self.assertEqual(matches, [ImageSearchResult(page['url'], 'Posters', 'Summary', image)])

    def test_image_url_with_optional_query_and_partial_region(self):
        image = {'url': 'https://example.com/image.png', 'region': {'x_min': 0.15, 'y_max': 0.9}}
        result = {
            'url': 'https://example.com/page',
            'image': {'url': None, 'thumbnail_url': None, 'image_alt': ''},
            'content': [
                {'type': 'text', 'text': 'First'},
                {'type': 'image', 'img_alt': 'Poster', 'img_url': 'https://example.com/poster.png'},
                {'type': 'text', 'text': 'Last'},
            ],
        }
        requests.post.return_value.json.return_value = {'type': 'image_to_image', 'results': [result, result]}

        matches = search_deepseek('secret', '同款', 0, search_type='image_to_image', image=image)

        validate_url.assert_called_once_with(image['url'])
        self.assertEqual(
            requests.post.call_args.kwargs['json'],
            {'type': 'image_to_image', 'query': '同款', 'image': image, 'count': 1, 'need_content': True},
        )
        self.assertEqual(matches, [ImageSearchResult(result['url'], None, 'First\nPoster\nLast', result['image'])])

    def test_base64_image_without_query(self):
        image = {'base64': '+/8='}
        matches = search_deepseek('secret', None, 100, search_type='image_to_image', image=image)
        self.assertEqual(matches, [])
        validate_url.assert_not_called()
        self.assertEqual(
            requests.post.call_args.kwargs['json'],
            {'type': 'image_to_image', 'image': image, 'count': 50, 'need_content': True},
        )

    def test_rejects_incompatible_search_inputs_before_request(self):
        image = {'base64': 'YWI='}
        for kind, query, value in (
            ('invalid', 'query', None),
            ('text', 'query', image),
            ('text_to_image', 'query', image),
            ('text_to_image', None, None),
            ('text_to_image', '  ', None),
            ('text_to_image', '图' * 10001, None),
            ('image_to_image', '', image),
            ('image_to_image', None, None),
            ('image_to_image', None, {}),
            ('image_to_image', None, {**image, 'url': 'https://example.com/'}),
        ):
            with self.subTest(kind=kind, value=value), self.assertRaises(ValueError):
                search_deepseek('secret', query, 2, search_type=kind, image=value)
        requests.post.assert_not_called()

    def test_rejects_invalid_regions(self):
        for region in (
            {'x_min': 1},
            {'y_max': 0},
            {'x_min': 0.6, 'x_max': 0.5},
            {'y_min': -0.1},
            {'x_max': 1.1},
            {'y_max': float('nan')},
            {'x_max': True},
            {'x_max': '0.9'},
            {'width': 1},
            None,
        ):
            with self.subTest(region=region), self.assertRaises(ValueError):
                search_deepseek(
                    'secret', None, 1, search_type='image_to_image', image={'base64': 'YWI=', 'region': region}
                )
        requests.post.assert_not_called()

    def test_url_must_be_valid_and_pass_web_fetch_policy(self):
        for url in (
            'ftp://example.com/photo',
            'https:///photo',
            'https://user:secret@example.com/photo',
            'https://example.com/' + 'a' * 8192,
        ):
            with self.subTest(url=url[:60]), self.assertRaises(ValueError):
                search_deepseek('secret', None, 1, search_type='image_to_image', image={'url': url})
        validate_url.assert_not_called()
        validate_url.side_effect = ValueError('blocked')
        with self.assertRaisesRegex(ValueError, 'blocked'):
            search_deepseek('secret', None, 1, search_type='image_to_image', image={'url': 'http://127.0.0.1/'})
        requests.post.assert_not_called()

    def test_base64_must_be_standard_and_within_decoded_limit(self):
        for data in ('', 'data:image/png;base64,YWI=', '-_8=', 'YWI=\n', 'YWI'):
            with self.subTest(data=data), self.assertRaises(ValueError):
                search_deepseek('secret', None, 1, search_type='image_to_image', image={'base64': data})
        with patch.dict(search_deepseek.__globals__, DEEPSEEK_MAX_IMAGE_BYTES=2):
            for data in ('YWJj', 'YWJjZA=='):
                with self.subTest(data=data), self.assertRaises(ValueError):
                    search_deepseek('secret', None, 1, search_type='image_to_image', image={'base64': data})
            requests.post.assert_not_called()
            search_deepseek('secret', None, 1, search_type='image_to_image', image={'base64': 'YWI='})
            requests.post.assert_called_once()


if __name__ == '__main__':
    unittest.main()
