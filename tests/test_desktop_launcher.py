from vita_desktop_launcher import create_server


def test_desktop_server_binds_only_to_loopback():
    server = create_server(port=0)
    try:
        assert server.server_address[0] == "127.0.0.1"
        assert server.server_address[1] > 0
    finally:
        server.server_close()
