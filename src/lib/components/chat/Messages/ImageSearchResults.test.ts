import { render } from 'svelte/server';
import { describe, expect, it } from 'vitest';
import ImageSearchResults from './ImageSearchResults.svelte';

const link = 'https://example.com/article';
const url = 'https://example.com/image/%2Bx?sig=a+b%3D';

describe('image search results', () => {
	it('links the thumbnail to the full image and the title to its source', () => {
		const image = { url, thumbnail_url: 'https://example.com/preview', image_alt: 'A poster' };
		const { body } = render(ImageSearchResults, {
			props: { results: [{ link, title: 'Posters', image }] }
		});
		expect(body).toContain(`href="${url}"`);
		expect(body).toContain(`src="${image.thumbnail_url}"`);
		expect(body).toContain('alt="A poster"');
		expect(body).toContain(`href="${link}"`);
		expect(body).toContain('referrerpolicy="no-referrer"');
	});

	it('falls back to the full image and still lists pages with no preview', () => {
		const { body } = render(ImageSearchResults, {
			props: {
				results: [
					{ link, image: { url, thumbnail_url: null } },
					{ link, title: 'Source only', image: { url: null, thumbnail_url: null } }
				]
			}
		});
		expect(body).toContain(`src="${url}"`);
		expect(body).toContain('Source only');
		expect(body.match(/<img /g)).toHaveLength(1);
	});

	it('ignores unsafe image and page links', () => {
		const { body } = render(ImageSearchResults, {
			props: {
				results: [
					{ link, image: { url: 'javascript:alert(1)', thumbnail_url: '/api/private' } },
					{ link: 'data:text/html,test', image: { url } },
					{ link, image: { url: 'https://name:pass@example.org/image' } }
				]
			}
		});
		expect(body).not.toContain('<img');
		expect(body).not.toContain('data:');
		expect(body).not.toContain('javascript:');
	});
});
