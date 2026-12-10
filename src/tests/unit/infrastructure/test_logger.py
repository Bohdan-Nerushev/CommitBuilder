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


def test_cli_main_callback_configures_logging(mocker) -> None:
    mock_configure = mocker.patch(
        "commit_builder.cli.app.configure_logging"
    )
    mock_bind = mocker.patch(
        "structlog.contextvars.bind_contextvars"
    )

    from commit_builder.cli.app import main

    main(debug=True)

    mock_configure.assert_called_once_with(debug=True)
    mock_bind.assert_called_once()
    _args, kwargs = mock_bind.call_args
    assert "correlation_id" in kwargs

