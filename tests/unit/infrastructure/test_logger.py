import logging

from commit_builder.infrastructure.logging import configure_logging


def test_configure_logging(mocker) -> None:
    mock_mkdir = mocker.patch("pathlib.Path.mkdir")
    mock_handler = mocker.patch("logging.handlers.RotatingFileHandler")
    mock_basic_config = mocker.patch("logging.basicConfig")
    mock_structlog_configure = mocker.patch("structlog.configure")

    configure_logging(debug=True)

    mock_mkdir.assert_called_once_with(parents=True, exist_ok=True)
    mock_handler.assert_called_once()
    mock_basic_config.assert_called_once_with(
        level=logging.DEBUG, handlers=[mock_handler.return_value]
    )
    mock_structlog_configure.assert_called_once()
