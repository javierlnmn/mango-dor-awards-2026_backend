from imagekit import ImageSpec
from imagekit.cachefiles.strategies import Optimistic
from imagekit.processors import ResizeToFit, Transpose


class Thumbnail(ImageSpec):
    processors = [Transpose(), ResizeToFit(width=500, height=500)]
    format = 'WEBP'
    options = {'quality': 75}
    cachefile_strategy = Optimistic
