<script lang="ts">
	export let results: {
		link?: string;
		title?: string;
		image?: { url?: string | null; thumbnail_url?: string | null; image_alt?: string };
	}[];

	// Validate the protocol without rewriting the provider's signed URLs.
	function httpUrl(value?: string | null) {
		if (typeof value !== 'string') return;
		try {
			const url = new URL(value);
			if (['http:', 'https:'].includes(url.protocol) && !url.username && !url.password)
				return value;
		} catch {
			return;
		}
	}
</script>

<div class="flex gap-3 overflow-x-auto pb-1">
	{#each results as item}
		{@const source = httpUrl(item?.link)}
		{@const full = httpUrl(item?.image?.url)}
		{@const preview = httpUrl(item?.image?.thumbnail_url) ?? full}
		{@const title = item?.title || item?.image?.image_alt || source}
		{#if source}
			<div class="w-36 shrink-0 space-y-1">
				{#if preview}
					<a href={full ?? preview} target="_blank" rel="noopener noreferrer">
						<img
							src={preview}
							alt={item.image?.image_alt || title}
							loading="lazy"
							referrerpolicy="no-referrer"
							class="h-24 w-full rounded-lg bg-base-50 object-contain text-xs dark:bg-base-900"
						/>
					</a>
				{/if}
				<a
					href={source}
					target="_blank"
					rel="noopener noreferrer"
					class="line-clamp-2 text-xs text-base-600 hover:underline dark:text-base-300">{title}</a
				>
			</div>
		{/if}
	{/each}
</div>
