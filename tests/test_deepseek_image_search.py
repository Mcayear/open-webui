"""Exercise DeepSeek search through the native tool registry and the retrieval API."""

import asyncio
import base64
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

PNG = 'iVBORw0KGgoAAAANSUhEUgAAAAwAAAAMCAIAAADZF8uwAAAADklEQVR4nGNgGAVDFQAAAbwAATg0HvcAAAAASUVORK5CYII='


class DeepSeekImageSearchTest(unittest.TestCase):
    def test_image_search(self):
        if __name__ != '__main__':
            # Backend imports read deployment settings at startup. Isolate them from the test runner.
            subprocess.run([sys.executable, __file__], check=True)
            return

        config = {
            'web.search.enable': True,
            'web.search.engine': 'deepseek',
            'web.search.result_count': 2,
            'web.search.concurrent_requests': 1,
            'web.search.domain.filter_list': ['example.com'],
            'web.search.deepseek_search_api_key': 'test-only',
            'user.permissions': {'features': {'web_search': True}},
        }
        user = UserModel(
            id='one', name='One', email='a@example.com', role='user', created_at=1, updated_at=1, last_active_at=1
        )
        message = {
            'files': [
                {'type': 'file', 'content_type': 'text/plain'},
                {'type': 'image', 'url': f'data:image/png;base64,{PNG}'},
                {'type': 'file', 'content_type': 'image/png', 'url': '/api/v1/files/photo/content'},
            ]
        }
        self.params = {'__user__': user.model_dump(), '__metadata__': {'user_message': message}}
        self.user = user
        self.config = config
        self.enterContext(patch.object(Config, 'get_many', side_effect=lambda *keys: {k: config.get(k) for k in keys}))
        self.enterContext(patch.object(Config, 'get', side_effect=config.get))
        self.enterContext(patch.object(tools, 'get_permissions', return_value=config['user.permissions']))
        self.enterContext(patch('open_webui.retrieval.web.utils.resolve_hostname', return_value=(['8.8.8.8'], [])))
        self.post = self.enterContext(patch('requests.post'))
        image = {'url': 'https://cdn.example.org/image?key=x%2Fy', 'thumbnail_url': None, 'image_alt': '海报'}
        self.post.return_value.json.return_value = {
            'results': [
                {'url': 'https://blocked.example.org/page', 'image': image},
                {'url': 'https://example.com/page', 'title': 'Title', 'summary': 'Summary', 'image': image},
            ]
        }
        self.page = {'link': 'https://example.com/page', 'title': 'Title', 'snippet': 'Summary'}
        self.expected = [{**self.page, 'image': image}]

        for check in (self.check_registration, self.check_native_tool, self.check_attachments, self.check_web_api):
            with self.subTest(check=check.__name__):
                self.post.reset_mock()
                asyncio.run(check())

    async def registry(self, enabled=True):
        request = SimpleNamespace(state=SimpleNamespace())
        return await tools.get_builtin_tools(request, self.params, features={'web_search': enabled})

    async def check_registration(self):
        self.assertNotIn('search_images', await self.registry(False))
        for settings in ({'web.search.engine': 'searxng'}, {'web.search.enable': False}):
            with patch.dict(self.config, settings):
                self.assertNotIn('search_images', await self.registry())
        with patch.dict(self.config['user.permissions']['features'], web_search=False):
            self.assertNotIn('search_images', await self.registry())

    async def check_native_tool(self):
        registered = await self.registry()
        self.assertEqual(json.loads(await registered['search_web']['callable'](query='海报')), [self.page])
        tool = registered['search_images']
        self.assertEqual(
            set(tool['spec']['parameters']['properties']), {'query', 'count', 'image_url', 'image_index', 'region'}
        )
        search = tool['callable']
        self.assertEqual(json.loads(await search(query='海报', count=9)), self.expected)
        self.assertEqual(
            self.post.call_args.kwargs['json'],
            {'query': '海报', 'type': 'text_to_image', 'count': 2, 'need_content': True},
        )
        url = 'https://example.org/query.png'
        region = {'x_min': 0.2, 'x_max': 0.8}
        self.assertEqual(json.loads(await search(image_url=url, query='同款', region=region)), self.expected)
        self.assertEqual(self.post.call_args.kwargs['json']['image'], {'url': url, 'region': region})
        self.assertEqual(self.post.call_args.kwargs['json']['type'], 'image_to_image')
        self.post.reset_mock()
        for args in ({'image_index': 0}, {'image_url': url, 'image_index': 1}, {'query': 'x', 'region': region}):
            self.assertIn('error', json.loads(await search(**args)))
        with patch.dict(self.config, {'web.search.engine': 'searxng'}):
            self.assertIn('error', json.loads(await search(query='海报')))
        with patch('open_webui.retrieval.web.utils.resolve_hostname', return_value=(['127.0.0.1'], [])):
            self.assertIn('error', json.loads(await search(image_url=url)))
        self.post.assert_not_called()

    async def check_attachments(self):
        search = (await self.registry())['search_images']['callable']
        self.assertEqual(json.loads(await search(image_index=1)), self.expected)
        payload = self.post.call_args.kwargs['json']
        self.assertEqual(payload['type'], 'image_to_image')
        self.assertEqual(payload['image'], {'base64': PNG})
        self.assertNotIn('query', payload)

        path = Path(os.environ['DATA_DIR']) / 'photo.png'
        path.write_bytes(base64.b64decode(PNG))
        photo = SimpleNamespace(id='photo', user_id=self.user.id, path=str(path), meta={})
        with (
            patch.object(files, 'get_max_file_size_bytes', return_value=None) as size_limit,
            patch.object(files.Files, 'get_file_by_id', return_value=photo) as lookup,
            patch.object(files.Storage, 'get_file', return_value=path) as read,
            patch.object(files, 'has_access_to_file', return_value=False),
        ):
            self.assertEqual(json.loads(await search(image_index=2)), self.expected)
            lookup.assert_awaited_once_with('photo')
            self.assertEqual(self.post.call_args.kwargs['json']['image'], {'base64': PNG})
            # Regular uploads use the bare ID as the URL. Keep the size cap local to image search.
            with patch.dict(self.params['__metadata__']['user_message']['files'][2], url='photo'):
                self.assertEqual(json.loads(await search(image_index=2)), self.expected)
            size_limit.return_value = 1
            self.assertIsNone(await files.get_image_base64_from_file_id('photo', self.user, max_bytes=1024))
            size_limit.return_value = 1024
            self.assertIsNone(await files.get_image_base64_from_file_id('photo', self.user, max_bytes=1))
            self.assertEqual(
                await files.get_image_base64_from_file_id('photo', self.user), f'data:image/png;base64,{PNG}'
            )
            self.post.reset_mock()
            read.reset_mock()
            photo.user_id = 'another-user'
            self.assertIn('error', json.loads(await search(image_index=2)))
            read.assert_not_called()
        with patch.dict(self.params['__metadata__']['user_message'], user_id='another-user'):
            self.assertIn('error', json.loads(await search(image_index=1)))
        self.post.assert_not_called()

    async def check_web_api(self):
        app = FastAPI()
        app.include_router(retrieval.router)
        app.dependency_overrides[retrieval.get_verified_user] = lambda: self.user
        endpoint = '/process/web/search'
        reverse = {'type': 'image_to_image', 'image': {'base64': PNG}}
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
            with patch.object(retrieval, 'has_permission', return_value=False):
                self.assertEqual((await client.post(endpoint, json=reverse)).status_code, 403)
                self.post.assert_not_called()
            with (
                patch.object(retrieval, 'has_permission', return_value=True),
                patch.object(retrieval, 'get_web_loader') as loader,
            ):
                multiple = {**reverse, 'queries': ['a', 'b']}
                self.assertEqual((await client.post(endpoint, json=multiple)).status_code, 422)
                with (
                    patch.dict(self.config, {'web.search.engine': 'searxng'}),
                    patch.object(retrieval.log, 'exception'),
                ):
                    self.assertEqual((await client.post(endpoint, json=reverse)).status_code, 400)
                self.post.assert_not_called()
                response = await client.post(endpoint, json=reverse)
                self.assertEqual(response.json()['items'], self.expected)
                self.assertNotIn('query', self.post.call_args.kwargs['json'])
                self.config['web.search.concurrent_requests'] = 0
                response = await client.post(endpoint, json={'type': 'text_to_image', 'queries': ['海报']})
                self.assertEqual(response.json()['items'], self.expected)
                loader.assert_not_called()
                self.config.update(
                    {'web.search.bypass_web_loader': True, 'web.search.bypass_embedding_and_retrieval': True}
                )
                response = await client.post(endpoint, json={'queries': ['海报']})
                self.assertEqual(response.json()['items'], [self.page])
                self.assertEqual(response.json()['docs'][0]['content'], 'Summary')


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
    with tempfile.TemporaryDirectory() as tmp:
        os.environ.update(
            PYTHON_DOTENV_DISABLED='1',
            OFFLINE_MODE='true',
            ENABLE_LOCAL_WEB_FETCH='false',
            WEB_FETCH_FILTER_LIST='',
            DATA_DIR=tmp,
            DATABASE_URL=f'sqlite:///{Path(tmp).as_posix()}/test.db',
            STATIC_DIR=str(Path(tmp) / 'static'),
            ENABLE_DB_MIGRATIONS='false',
            USE_SLIM_DOCKER='true',
            WEBUI_SECRET_KEY='test-key',
        )
        import httpx
        from fastapi import FastAPI
        from open_webui.models.config import Config
        from open_webui.models.users import UserModel
        from open_webui.routers import retrieval
        from open_webui.utils import files, tools

        unittest.main()
