"""Database models and operations for bustag."""

from datetime import date, datetime
import json
import operator
from functools import reduce
from typing import List, Tuple, Optional, Dict, Any
from enum import IntEnum
from collections import defaultdict

from peewee import (
    Model, SqliteDatabase, CharField, DateField, DateTimeField,
    TextField, ForeignKeyField, IntegerField, IntegrityError, JOIN
)

from bustag.util import logger, get_data_path

# Database configuration
DB_FILE = 'bus.db'
db = SqliteDatabase(get_data_path(DB_FILE))


class BaseModel(Model):
    """Base model class for all database models."""
    
    class Meta:
        database = db
        legacy_table_names = False


class ExistError(Exception):
    """Exception raised when an item already exists."""
    pass


class RateType(IntEnum):
    """Rate type enumeration."""
    NOT_RATE = 0
    USER_RATE = 1
    SYSTEM_RATE = 2


class RateValue(IntEnum):
    """Rate value enumeration."""
    LIKE = 1
    DISLIKE = 0


class Item(BaseModel):
    """Item model representing bus items."""
    
    title = CharField()
    fanhao = CharField()
    url = CharField(unique=True)
    release_date = DateField()
    add_date = DateTimeField(default=datetime.now)
    meta_info = TextField()
    
    def __repr__(self) -> str:
        return f'<Item:{self.id} {self.title}>'
    
    @staticmethod
    def saveit(meta_info: Dict[str, Any]) -> 'Item':
        """Save an item to the database.
        
        Args:
            meta_info: Dictionary containing item metadata.
            
        Returns:
            Item: The saved item instance.
            
        Raises:
            ExistError: If the item already exists.
        """
        item_release_date = date.fromisoformat(meta_info.pop('release_date'))
        item_fanhao = meta_info.pop('fanhao')
        item_title = meta_info.pop('title')
        item_url = meta_info.pop('url')
        item_meta = json.dumps(meta_info)
        
        try:
            item = Item.create(
                fanhao=item_fanhao,
                title=item_title,
                url=item_url,
                release_date=item_release_date,
                meta_info=item_meta
            )
            logger.debug(f'Saved item: {item}')
        except IntegrityError:
            raise ExistError()
        
        return item
    
    @staticmethod
    def loadit(item: 'Item') -> None:
        """Load additional data for an item.
        
        Args:
            item: The item to load data for.
        """
        from bustag.util import format_datetime
        
        meta = json.loads(item.meta_info)
        item.cover_img_url = meta['cover_img_url']
        
        tags = []
        series = item.fanhao.split('-')[0]
        for t in item.tags_list:
            tags.append(t.tag.value)
        tags.append(series)
        item.tags = set(tags)
        item.add_date = format_datetime(item.add_date)
    
    @staticmethod
    def getit(item_id: int) -> 'Item':
        """Get an item by ID.
        
        Args:
            item_id: The item ID.
            
        Returns:
            Item: The item instance.
        """
        return Item.get_by_id(item_id)
    
    @staticmethod
    def get_tags_dict(item: 'Item') -> None:
        """Get tags dictionary for an item.
        
        Args:
            item: The item to get tags for.
        """
        tags_dict = defaultdict(list)
        for t in item.tags_list:
            if t.tag.type_ in ['genre', 'star']:
                tags_dict[t.tag.type_].append(t.tag.value)
        item.tags_dict = tags_dict


class Tag(BaseModel):
    """Tag model representing tags for items."""
    
    type_ = CharField(column_name='type')
    value = CharField(unique=True)
    url = CharField()
    
    def __repr__(self) -> str:
        return f'<Tag {self.value}>'
    
    @staticmethod
    def saveit(tag_info: Any) -> 'Tag':
        """Save a tag to the database.
        
        Args:
            tag_info: Tag information object.
            
        Returns:
            Tag: The saved or existing tag instance.
        """
        try:
            tag = Tag.create(
                type_=tag_info.type,
                value=tag_info.value,
                url=tag_info.link
            )
            logger.debug(f'Saved tag: {tag}')
        except IntegrityError:
            tag = Tag.get(Tag.value == tag_info.value)
        
        return tag


class ItemTag(BaseModel):
    """ItemTag model representing the relationship between items and tags."""
    
    item = ForeignKeyField(Item, backref='tags_list')
    tag = ForeignKeyField(Tag, backref='items')
    
    def __repr__(self) -> str:
        return f'<ItemTag {self.item.title} - {self.tag.value}>'
    
    @staticmethod
    def saveit(item: Item, tag: Tag) -> 'ItemTag':
        """Save an item-tag relationship.
        
        Args:
            item: The item instance.
            tag: The tag instance.
            
        Returns:
            ItemTag: The saved item-tag instance.
        """
        try:
            item_tag = ItemTag.create(item=item, tag=tag)
            logger.debug(f'Saved tag_item: {item_tag}')
        except Exception as ex:
            logger.exception(ex)
        
        return item_tag


class ItemRate(BaseModel):
    """ItemRate model representing user/system ratings for items."""
    
    rate_type = IntegerField()
    rate_value = IntegerField()
    item = ForeignKeyField(Item, backref='rated_items', unique=True)
    rate_time = DateTimeField(default=datetime.now)
    
    @staticmethod
    def saveit(rate_type: int, rate_value: int, item: Item) -> 'ItemRate':
        """Save an item rating.
        
        Args:
            rate_type: The rate type (USER_RATE or SYSTEM_RATE).
            rate_value: The rate value (LIKE or DISLIKE).
            item: The item being rated.
            
        Returns:
            ItemRate: The saved rating instance.
        """
        try:
            item_rate = ItemRate.create(
                item=item,
                rate_type=rate_type,
                rate_value=rate_value
            )
            logger.debug(f'Saved ItemRate: {item_rate}')
        except Exception as ex:
            logger.exception(ex)
        
        return item_rate
    
    @staticmethod
    def get_by_itemid(item_id: int) -> Optional['ItemRate']:
        """Get a rating by item ID.
        
        Args:
            item_id: The item ID.
            
        Returns:
            Optional[ItemRate]: The rating instance or None.
        """
        item_rates = ItemRate.select().where(ItemRate.item_id == item_id).limit(1)
        return item_rates[0] if len(item_rates) > 0 else None


def save(meta_info: Dict[str, Any], tags: List[Any]) -> None:
    """Save an item with its tags to the database.
    
    Args:
        meta_info: Item metadata dictionary.
        tags: List of tag information objects.
    """
    item_title = meta_info['title']
    try:
        item = Item.saveit(meta_info)
    except ExistError:
        logger.debug(f'Item exists: {item_title}')
    else:
        for tag_info in tags:
            tag = Tag.saveit(tag_info)
            ItemTag.saveit(item, tag)


def get_items(
    rate_type: Optional[int] = None,
    rate_value: Optional[int] = None,
    page: int = 1,
    page_size: int = 10
) -> Tuple[List[Item], Tuple[int, int, int, int]]:
    """Get items based on filtering conditions.
    
    Args:
        rate_type: Filter by rate type (optional).
        rate_value: Filter by rate value (optional).
        page: Page number for pagination.
        page_size: Number of items per page.
        
    Returns:
        Tuple containing list of items and pagination info.
    """
    items = []
    clauses = []
    
    if rate_type is not None:
        clauses.append(ItemRate.rate_type == rate_type)
    else:
        clauses.append(ItemRate.rate_type.is_null())
    
    if rate_value is not None:
        clauses.append(ItemRate.rate_value == rate_value)
    
    query = (Item.select(Item, ItemRate)
             .join(ItemRate, JOIN.LEFT_OUTER, attr='item_rate')
             .where(reduce(operator.and_, clauses))
             .order_by(Item.id.desc()))
    
    total_items = query.count()
    
    if page is not None:
        query = query.paginate(page, page_size)
    
    for item in query:
        Item.loadit(item)
        if hasattr(item, 'item_rate'):
            item.rate_value = item.item_rate.rate_value
        else:
            item.rate_value = None
        items.append(item)
    
    total_pages = (total_items + page_size - 1) // page_size
    page_info = (total_items, total_pages, page, page_size)
    
    return items, page_info


def init_db() -> None:
    """Initialize the database and create tables."""
    db.connect()
    db.create_tables([Item, Tag, ItemTag, ItemRate])


# Auto-initialize database on import
init_db()
