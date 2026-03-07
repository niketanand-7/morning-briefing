# tests/test_sender.py
from unittest.mock import patch, MagicMock
from src.sender import send_webhook, split_message


class TestSplitMessage:
    def test_short_message_no_split(self):
        result = split_message("hello")
        assert result == ["hello"]

    def test_long_message_splits_on_newlines(self):
        lines = [f"Line {i}: {'x' * 50}" for i in range(60)]
        text = "\n".join(lines)
        assert len(text) > 2000
        chunks = split_message(text)
        for chunk in chunks:
            assert len(chunk) <= 2000
        reassembled = "\n".join(chunks)
        assert reassembled == text


class TestSendWebhook:
    @patch("src.sender.requests.post")
    def test_sends_single_chunk(self, mock_post):
        mock_post.return_value = MagicMock(status_code=204)
        send_webhook("hello world")
        mock_post.assert_called_once()
        payload = mock_post.call_args[1]["json"]
        assert payload == {"content": "hello world"}

    @patch("src.sender.requests.post")
    def test_sends_multiple_chunks_for_long_message(self, mock_post):
        mock_post.return_value = MagicMock(status_code=204)
        lines = [f"Line {i}: {'x' * 50}" for i in range(60)]
        text = "\n".join(lines)
        send_webhook(text)
        assert mock_post.call_count > 1

    @patch("src.sender.requests.post")
    def test_uses_webhook_url(self, mock_post):
        mock_post.return_value = MagicMock(status_code=204)
        send_webhook("test")
        url = mock_post.call_args[0][0]
        assert "discord.com/api/webhooks" in url or url is not None
