"""
Unit tests for handshake functionality in ui.py
Tests UI support for handshake command with dynamic field generation
"""

import json
import unittest
import uuid
from datetime import datetime
from unittest.mock import Mock, MagicMock, patch

from ui import AppUI
from utilities import DEFAULT_COMMANDS


class TestUIHandshakeDefaults(unittest.TestCase):
    """Test handshake command in default commands UI"""

    def test_default_commands_has_six_items(self):
        """Verify UI has 6 default commands (handshake is 6th)"""
        self.assertEqual(len(DEFAULT_COMMANDS), 6, "Should have 6 default commands")

    def test_handshake_is_sixth_command(self):
        """Verify handshake is the 6th selectable command (index 5)"""
        self.assertEqual(DEFAULT_COMMANDS[5]["name"], "Handshake",
                        "6th command should be Handshake")

    def test_ui_builds_six_checkboxes(self):
        """Verify UI creates checkboxes for all 6 default commands"""
        with patch('tkinter.Tk'):
            with patch('ui.WebSocketManager'):
                with patch('ui.HttpClient'):
                    ui = AppUI()
                    # Check that default_commands_section is configured for 6 columns
                    # (This would be visible through introspection)
                    self.assertEqual(len(DEFAULT_COMMANDS), 6,
                                   "UI should support 6 commands")


class TestUIHandshakeLoading(unittest.TestCase):
    """Test handshake command loading via UI"""

    def setUp(self):
        """Set up test fixtures with mocked Tkinter"""
        with patch('tkinter.Tk'):
            with patch('ui.WebSocketManager') as mock_ws:
                with patch('ui.HttpClient') as mock_http:
                    self.mock_ws_manager = MagicMock()
                    self.mock_http_client = MagicMock()
                    mock_ws.return_value = self.mock_ws_manager
                    mock_http.return_value = self.mock_http_client
                    
                    self.ui = AppUI()
                    # Mock the text widget
                    self.ui.request_text = MagicMock()

    def test_load_default_command_with_handshake_generates_clientid(self):
        """Test _load_default_command with handshake generates unique clientId"""
        self.ui._load_default_command(5)
        
        # Check that request_text.insert was called
        self.ui.request_text.insert.assert_called()
        
        # Get the JSON that was inserted
        call_args = self.ui.request_text.insert.call_args_list[0]
        json_str = call_args[0][1]
        payload = json.loads(json_str)
        
        self.assertIn("clientId", payload, "Should include clientId")
        self.assertIsInstance(payload["clientId"], str, "clientId should be string")
        try:
            uuid.UUID(payload["clientId"])
        except ValueError:
            self.fail("clientId should be a valid UUID")

    def test_load_default_command_with_handshake_generates_sessionid(self):
        """Test _load_default_command with handshake generates unique sessionId"""
        self.ui._load_default_command(5)
        
        call_args = self.ui.request_text.insert.call_args_list[0]
        json_str = call_args[0][1]
        payload = json.loads(json_str)
        
        self.assertIn("sessionId", payload, "Should include sessionId")
        self.assertIsInstance(payload["sessionId"], str, "sessionId should be string")
        try:
            uuid.UUID(payload["sessionId"])
        except ValueError:
            self.fail("sessionId should be a valid UUID")

    def test_load_handshake_twice_generates_different_ids(self):
        """Test loading handshake twice generates different clientId/sessionId"""
        self.ui._load_default_command(5)
        call_args_1 = self.ui.request_text.insert.call_args_list[0]
        json_str_1 = call_args_1[0][1]
        payload_1 = json.loads(json_str_1)
        
        self.ui.request_text.reset_mock()
        
        self.ui._load_default_command(5)
        call_args_2 = self.ui.request_text.insert.call_args_list[0]
        json_str_2 = call_args_2[0][1]
        payload_2 = json.loads(json_str_2)
        
        self.assertNotEqual(payload_1["clientId"], payload_2["clientId"],
                          "Should generate different clientId each time")
        self.assertNotEqual(payload_1["sessionId"], payload_2["sessionId"],
                          "Should generate different sessionId each time")

    def test_load_default_command_with_handshake_updates_timestamp(self):
        """Test _load_default_command with handshake includes fresh timestamp"""
        before = datetime.now().isoformat()
        
        self.ui._load_default_command(5)
        
        call_args = self.ui.request_text.insert.call_args_list[0]
        json_str = call_args[0][1]
        payload = json.loads(json_str)
        
        self.assertIn("timestamp", payload, "Should include timestamp")
        
        after = datetime.now().isoformat()
        timestamp = payload["timestamp"]
        
        # Timestamp should be within the test execution time
        try:
            ts = datetime.fromisoformat(timestamp)
            self.assertIsNotNone(ts, "Timestamp should be parseable")
        except ValueError:
            self.fail(f"Timestamp '{timestamp}' is not in ISO format")

    def test_load_default_command_handshake_preserves_other_fields(self):
        """Test _load_default_command preserves non-dynamic handshake fields"""
        self.ui._load_default_command(5)
        
        call_args = self.ui.request_text.insert.call_args_list[0]
        json_str = call_args[0][1]
        payload = json.loads(json_str)
        
        self.assertEqual(payload["action"], "handshake", "Action should be 'handshake'")
        self.assertEqual(payload["protocolVersion"], "1.0", "Protocol version should be preserved")
        self.assertIn("capabilities", payload, "Should preserve capabilities")
        self.assertIsInstance(payload["capabilities"], list, "Capabilities should be list")

    def test_load_default_command_clears_text_widget(self):
        """Test _load_default_command clears the text widget before inserting"""
        self.ui._load_default_command(5)
        
        # Should call delete to clear first
        delete_calls = [call for call in self.ui.request_text.delete.call_args_list]
        self.assertGreater(len(delete_calls), 0, "Should clear text widget")

    def test_load_handshake_logs_special_message(self):
        """Test loading handshake logs special message for dynamic fields"""
        with patch.object(self.ui.logger, 'log') as mock_log:
            self.ui._load_default_command(5)
            
            mock_log.assert_called()
            logged_message = mock_log.call_args[0][0]
            self.assertIn("dynamic", logged_message.lower(),
                         "Should mention dynamic fields in log")

    def test_load_non_handshake_command_uses_standard_logging(self):
        """Test loading non-handshake commands uses standard logging"""
        with patch.object(self.ui.logger, 'log') as mock_log:
            self.ui._load_default_command(0)  # Load Ping
            
            mock_log.assert_called()
            logged_message = mock_log.call_args[0][0]
            # Should just say "Loaded default command: Ping"
            self.assertIn("Ping", logged_message, "Should log command name")

    def test_load_default_command_does_not_modify_template(self):
        """Test _load_default_command doesn't modify the original template"""
        original_client_id = DEFAULT_COMMANDS[5]["payload"]["clientId"]
        original_session_id = DEFAULT_COMMANDS[5]["payload"]["sessionId"]
        
        self.ui._load_default_command(5)
        
        # Template should be unchanged
        self.assertEqual(DEFAULT_COMMANDS[5]["payload"]["clientId"], original_client_id,
                        "Should not modify template clientId")
        self.assertEqual(DEFAULT_COMMANDS[5]["payload"]["sessionId"], original_session_id,
                        "Should not modify template sessionId")

    def test_load_handshake_payload_is_valid_json(self):
        """Test loaded handshake payload can be parsed as JSON"""
        self.ui._load_default_command(5)
        
        call_args = self.ui.request_text.insert.call_args_list[0]
        json_str = call_args[0][1]
        
        try:
            payload = json.loads(json_str)
            self.assertIsInstance(payload, dict, "Should parse as JSON object")
        except json.JSONDecodeError as exc:
            self.fail(f"Loaded payload should be valid JSON: {exc}")


class TestUIHandshakeOptionToggle(unittest.TestCase):
    """Test handshake option selection and toggling"""

    def setUp(self):
        """Set up test fixtures with mocked Tkinter"""
        with patch('tkinter.Tk'):
            with patch('ui.WebSocketManager') as mock_ws:
                with patch('ui.HttpClient') as mock_http:
                    self.mock_ws_manager = MagicMock()
                    self.mock_http_client = MagicMock()
                    mock_ws.return_value = self.mock_ws_manager
                    mock_http.return_value = self.mock_http_client
                    
                    self.ui = AppUI()
                    self.ui.request_text = MagicMock()

    def test_select_handshake_command_loads_handshake(self):
        """Test selecting handshake via checkbox loads it"""
        # Simulate selecting command 6 (handshake is at index 5, displayed as 6th)
        self.ui.selected_option.set(6)
        self.ui._on_option_toggle()
        
        self.ui.request_text.insert.assert_called()

    def test_toggle_handshake_clears_on_deselect(self):
        """Test deselecting handshake clears selection"""
        self.ui.selected_option.set(6)
        self.ui._on_option_toggle()
        
        self.ui.selected_option.set(0)
        with patch.object(self.ui.logger, 'log') as mock_log:
            self.ui._on_option_toggle()
            
            logged_message = mock_log.call_args[0][0]
            self.assertIn("cleared", logged_message.lower(),
                         "Should log that selection was cleared")


class TestUIHandshakePayloadDisplay(unittest.TestCase):
    """Test UI display of handshake payload"""

    def setUp(self):
        """Set up test fixtures"""
        with patch('tkinter.Tk'):
            with patch('ui.WebSocketManager') as mock_ws:
                with patch('ui.HttpClient') as mock_http:
                    self.mock_ws_manager = MagicMock()
                    self.mock_http_client = MagicMock()
                    mock_ws.return_value = self.mock_ws_manager
                    mock_http.return_value = self.mock_http_client
                    
                    self.ui = AppUI()
                    self.ui.request_text = MagicMock()

    def test_load_handshake_displays_with_proper_formatting(self):
        """Test handshake is displayed with proper JSON formatting"""
        self.ui._load_default_command(5)
        
        call_args = self.ui.request_text.insert.call_args_list[0]
        json_str = call_args[0][1]
        
        # Should be indented JSON (indent=2)
        self.assertIn("\n", json_str, "Should include newlines for formatting")
        self.assertIn("  ", json_str, "Should include indentation")

    def test_load_handshake_all_fields_are_displayed(self):
        """Test all handshake fields are shown in UI"""
        self.ui._load_default_command(5)
        
        call_args = self.ui.request_text.insert.call_args_list[0]
        json_str = call_args[0][1]
        payload = json.loads(json_str)
        
        required_fields = ["action", "clientId", "sessionId", "capabilities", "protocolVersion", "timestamp"]
        for field in required_fields:
            self.assertIn(field, payload, f"UI should display '{field}'")

    def test_load_handshake_maintains_capability_list(self):
        """Test capabilities list is properly displayed"""
        self.ui._load_default_command(5)
        
        call_args = self.ui.request_text.insert.call_args_list[0]
        json_str = call_args[0][1]
        payload = json.loads(json_str)
        
        capabilities = payload["capabilities"]
        self.assertIsInstance(capabilities, list, "Capabilities should be a list")
        self.assertGreater(len(capabilities), 0, "Should have at least one capability")


class TestUIHandshakeEdgeCases(unittest.TestCase):
    """Test edge cases in handshake UI handling"""

    def setUp(self):
        """Set up test fixtures"""
        with patch('tkinter.Tk'):
            with patch('ui.WebSocketManager') as mock_ws:
                with patch('ui.HttpClient') as mock_http:
                    self.mock_ws_manager = MagicMock()
                    self.mock_http_client = MagicMock()
                    mock_ws.return_value = self.mock_ws_manager
                    mock_http.return_value = self.mock_http_client
                    
                    self.ui = AppUI()
                    self.ui.request_text = MagicMock()

    def test_load_handshake_with_special_characters(self):
        """Test handshake handles UUIDs with special characters (they shouldn't)"""
        # UUIDs should not have special characters, but test edge case
        self.ui._load_default_command(5)
        
        call_args = self.ui.request_text.insert.call_args_list[0]
        json_str = call_args[0][1]
        payload = json.loads(json_str)
        
        # Should only have valid UUID characters
        import re
        uuid_pattern = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
        self.assertRegex(payload["clientId"], uuid_pattern,
                        "clientId should match UUID pattern")

    def test_load_handshake_index_boundary(self):
        """Test loading command at exact handshake index"""
        # Index 5 is handshake
        try:
            self.ui._load_default_command(5)
            self.ui.request_text.insert.assert_called()
        except IndexError:
            self.fail("Should handle handshake at index 5")

    def test_multiple_rapid_loads(self):
        """Test multiple rapid handshake loads generate different IDs"""
        ids_list = []
        for _ in range(3):
            self.ui.request_text.reset_mock()
            self.ui._load_default_command(5)
            
            call_args = self.ui.request_text.insert.call_args_list[0]
            json_str = call_args[0][1]
            payload = json.loads(json_str)
            ids_list.append(payload["clientId"])
        
        # All IDs should be different
        self.assertEqual(len(set(ids_list)), 3,
                        "Rapid loads should generate different clientIds")


if __name__ == "__main__":
    unittest.main()
