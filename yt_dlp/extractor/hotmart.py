import json

from .common import InfoExtractor
from ..utils import (
    ExtractorError,
    traverse_obj,
)


class HotmartEmbedIE(InfoExtractor):
    IE_NAME = 'hotmart:embed'
    IE_DESC = 'Hotmart embedded player'
    _VALID_URL = r'https?://player\.hotmart\.com/embed/(?P<id>[A-Za-z0-9_-]+)'

    def _real_extract(self, url):
        video_id = self._match_id(url)

        webpage = self._download_webpage(
            url, video_id, note='Downloading Hotmart embed page'
        )

        next_data = self._search_regex(
            r'<script[^>]+id="__NEXT_DATA__"[^>]*>(?P<json>{.+?})</script>',
            webpage,
            'NEXT_DATA',
            group='json'
        )

        data = json.loads(next_data)

        page_props = traverse_obj(data, (
            'props', 'pageProps'
        ))

        if not page_props:
            raise ExtractorError('Unable to find pageProps in __NEXT_DATA__')

        title = (
            page_props.get('title')
            or page_props.get('videoTitle')
            or f'Hotmart video {video_id}'
        )

        thumbnail = page_props.get('thumbnailUrl')

        app_data = traverse_obj(
            data, ('props', 'pageProps', 'applicationData')
        )

        media_assets = traverse_obj(app_data, ('mediaAssets',)) or []

        if not media_assets:
            raise ExtractorError('No mediaAssets found')

        # All entries point to the same master playlist → take first
        m3u8_url = traverse_obj(media_assets, (0, 'url'))
        if not m3u8_url:
            raise ExtractorError('No m3u8 URL found')

        formats = self._extract_m3u8_formats(
            m3u8_url,
            video_id,
            ext='mp4',
            entry_protocol='m3u8_native',
            m3u8_id='hls',
            fatal=True,
            headers={
                'Referer': 'https://player.hotmart.com/',
                'Origin': 'https://player.hotmart.com',
            },
        )

        for f in formats:
            f.setdefault('http_headers', {})
            f['http_headers'].update({
                'Referer': 'https://player.hotmart.com/',
                'Origin': 'https://player.hotmart.com',
            })

        return {
            'id': video_id,
            'title': title,
            'thumbnail': thumbnail,
            'formats': formats,
        }
