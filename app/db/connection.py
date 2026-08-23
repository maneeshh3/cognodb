"""Database connection management and driver lifecycle for CognoDB (Neo4j driver)."""
import logging
from contextlib import contextmanager
from typing import Generator, Optional, Tuple
from neo4j import GraphDatabase, Driver, Session, exceptions as neo4j_exceptions

from app.config import get_settings
from app.exceptions import DatabaseUnavailableError

logger = logging.getLogger("techgraph.db")

_driver: Optional[Driver] = None


def get_driver() -> Driver:
    """
    Get or initialize the singleton Neo4j/CognoDB driver.
    Thread-safe and safe for serverless reuse across invocations.
    """
    global _driver
    if _driver is not None:
        return _driver

    settings = get_settings()
    
    if not settings.has_credentials:
        logger.warning(
            "CognoDB credentials missing or incomplete in environment. "
            "Database features will run in degraded mode."
        )
        raise DatabaseUnavailableError("CognoDB connection credentials are not configured in environment.")

    try:
        logger.info(f"Initializing CognoDB driver connection to: {settings.cognodb_uri}")
        _driver = GraphDatabase.driver(
            settings.cognodb_uri,
            auth=(settings.cognodb_username, settings.cognodb_password),
            max_connection_lifetime=settings.db_max_connection_lifetime,
            max_connection_pool_size=settings.db_max_connection_pool_size,
            connection_acquisition_timeout=settings.db_connection_acquisition_timeout,
            connection_timeout=settings.db_connection_timeout,
        )
        return _driver
    except Exception as e:
        logger.error(f"Failed to create CognoDB driver: {e}")
        _driver = None
        raise DatabaseUnavailableError(f"Failed to initialize CognoDB connection: {str(e)}")


def verify_connection() -> Tuple[bool, Optional[str]]:
    """
    Verifies live connectivity to the CognoDB instance.
    Returns (is_healthy, error_message).
    """
    try:
        driver = get_driver()
        driver.verify_connectivity()
        # Also run a simple ping query
        with driver.session(database=get_settings().cognodb_database) as session:
            result = session.run("RETURN 1 AS ping")
            record = result.single()
            if record and record["ping"] == 1:
                return True, None
            return False, "Unexpected response from health ping query"
    except DatabaseUnavailableError as e:
        return False, e.message
    except neo4j_exceptions.AuthError as e:
        logger.error(f"CognoDB Authentication failed: {e}")
        return False, "Authentication failed. Check COGNODB_USERNAME and COGNODB_PASSWORD."
    except (neo4j_exceptions.ServiceUnavailable, neo4j_exceptions.DriverError, Exception) as e:
        logger.error(f"CognoDB connectivity check failed: {e}")
        return False, f"CognoDB instance unreachable: {str(e)}"


@contextmanager
def get_session(database: Optional[str] = None) -> Generator[Session, None, None]:
    """
    Context manager that yields a Neo4j session and handles clean closure.
    """
    settings = get_settings()
    db_name = database or settings.cognodb_database
    
    try:
        driver = get_driver()
    except DatabaseUnavailableError:
        raise
    except Exception as e:
        raise DatabaseUnavailableError(f"Database driver not available: {str(e)}")

    session = driver.session(database=db_name)
    try:
        yield session
    except neo4j_exceptions.Neo4jError as e:
        logger.error(f"Cypher execution error: {e.code} - {e.message}")
        raise
    except Exception as e:
        logger.error(f"Unexpected database error during session execution: {e}")
        raise
    finally:
        session.close()


def close_driver() -> None:
    """Closes active driver connections on application shutdown."""
    global _driver
    if _driver is not None:
        try:
            logger.info("Closing CognoDB driver connections...")
            _driver.close()
        except Exception as e:
            logger.warning(f"Error while closing CognoDB driver: {e}")
        finally:
            _driver = None
