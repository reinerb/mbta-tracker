class CollectorException(Exception):
    """
    Exceptions specifically thrown by the MBTA Collector.
    """


class ConfigError(CollectorException):
    """
    An exception raised if the environment variables are not valid.
    """


class StorageError(CollectorException):
    """
    An exception raised if there is an issue with storing data.
    """


class FetchError(CollectorException):
    """
    An exception raised if there is an issue fetching from an external API.
    """
