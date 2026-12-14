def test_hotkey_action_names_are_plain_strings():
    from horizons.gui.keylisteners.keyconfig import KeyConfig

    config = KeyConfig.__new__(KeyConfig)
    names = config.get_actions_by_name()

    assert names[:2] == ['LEFT', 'RIGHT']
    assert 'DEBUG' in names
    assert all(isinstance(name, str) and '.' not in name for name in names)
