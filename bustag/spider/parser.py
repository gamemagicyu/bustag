"""HTML parser to extract data for bustag."""

import re
from collections import namedtuple
from typing import Tuple, Dict, List, Any

from requests_html import HTML

Tag = namedtuple('Tag', ['type', 'value', 'link'])


def parse_item(text: str) -> Tuple[Dict[str, Any], List[Tag]]:
    """Parse item page HTML and extract metadata and tags.
    
    Args:
        text: HTML text content.
        
    Returns:
        Tuple containing:
            - Dictionary with item metadata
            - List of Tag namedtuples
    """
    html = HTML(html=text)
    
    # Extract title
    title_css = 'body > div.container > h3'
    title = html.find(title_css)[0].text
    
    # Extract cover image URL
    cover_img_css = 'body > div.container > div.row.movie > div.col-md-9.screencap > a'
    cover_img_url = html.find(cover_img_css)[0].attrs['href']
    
    # Extract tags section
    tags_css = 'body > div.container > div.row.movie > div.col-md-3.info'
    tags = html.find(tags_css)[0].find('p')
    
    release_date = tags[1].text
    length = tags[2].text
    
    # Build metadata dictionary
    meta: Dict[str, Any] = {}
    meta['fanhao'], meta['title'] = title.split(maxsplit=1)
    meta['cover_img_url'] = cover_img_url
    meta['release_date'] = release_date.split()[1]
    meta['length'] = re.search(r'\d+', length).group()
    
    # Extract tags
    tag_list: List[Tag] = []
    for tag in tags[3:]:
        links = tag.find('a')
        spans = tag.find('span.header')
        
        if spans and len(links) == 1:
            tag_type = spans[0].text
            tag_link = links[0].attrs['href']
            tag_value = links[0].text
            
            if tag_type and tag_value:
                tag_list.append(Tag(tag_type, tag_value, tag_link))
        else:
            for link in links:
                tag_link = link.attrs['href']
                tag_value = link.text
                tag_type = ''
                
                if 'genre' in tag_link:
                    tag_type = 'genre'
                if 'star' in tag_link:
                    tag_type = 'star'
                    
                if tag_type and tag_value:
                    tag_list.append(Tag(tag_type, tag_value, tag_link))
    
    return meta, tag_list
