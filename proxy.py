import logging
import requests
import typing
import random  # Added import for random module


class Proxies:
    def get_proxy(self) -> str:
        # A method to return the connection string to use as proxy
        raise NotImplementedError

    def get_available_proxies(self) -> int:
        raise NotImplementedError

    def get_proxy_list(self) -> typing.List[dict]:
        # Download the available proxies list
        raise NotImplementedError


class WebshareProxies(Proxies):
    def __init__(self, api_key: str):
        self._api_key = api_key
        self.proxies = []
        self.available_proxies = 0
        # Dictionary to track proxy usage counts
        self.proxy_usage = {}
        # Load the proxy list immediately on initialization
        if api_key:
            self.get_proxy_list()

    def get_available_proxies(self) -> int:
        return self.available_proxies

    def _download(self, next_page: str = ""):
        """Online doc: https://apidocs.webshare.io/proxy-list/list"""
        _base_url = (
            next_page
            or "https://proxy.webshare.io/api/v2/proxy/list/?mode=direct&page=1&page_size=50"
        )
        """{
          "count": 10,
          "next": null,
          "previous": null,
          "results": [
            {
              "id": "d-10513",
              "username": "username",
              "password": "password",
              "proxy_address": "1.2.3.4",
              "port": 8168,
              "valid": true,
              "last_verification": "2019-06-09T23:34:00.095501-07:00",
              "country_code": "US",
              "city_name": "New York",
              "created_at": "2022-06-14T11:58:10.246406-07:00"
            },
            ...
          ]
        }
        """
        response = requests.get(
            _base_url,
            headers={"Authorization": self._api_key},
        )

        return response.json()

    def get_proxy_list(self) -> typing.List[typing.Dict]:
        downloaded = self._download()
        while True:
            next_page = downloaded.get("next")
            if "results" in downloaded:
                for proxy in downloaded["results"]:
                    if proxy["valid"]:
                        self.proxies.append(
                            {
                                "username": proxy["username"],
                                "password": proxy["password"],
                                "ip": proxy["proxy_address"],
                                "port": proxy["port"],
                            }
                        )
                        self.available_proxies += 1
            else:
                break
            if next_page is None:
                break
            downloaded = self._download(next_page=next_page)
        logging.info(f"{self.available_proxies} proxies available")
        return self.proxies

    @staticmethod
    def _create_proxy_string(proxy: dict) -> str:
        try:
            return f"http://{proxy['username']}:{proxy['password']}@{proxy['ip']}:{proxy['port']}"
        except KeyError:
            return ""

    def get_proxy(self) -> str:
        """Get proxy string in the format 'http://username:password@ip:port'"""
        import random

        if not self._api_key:
            return ""

        if self.proxies:
            pass
        else:
            self.get_proxy_list()

        if self.proxies:
            proxy = random.choice(self.proxies)
            if proxy:
                return self._create_proxy_string(proxy)
        return ""
        
    async def get_proxy_config(self):
        """
        Get proxy configuration for crawl4ai in the format expected by run_config.clone(proxy_config=proxy)
        Returns an object with 'server', 'username', and 'password' attributes
        """
        class ProxyConfig:
            def __init__(self, server, username=None, password=None):
                self.server = server
                self.username = username
                self.password = password
                
        if not self.proxies:
            self.get_proxy_list()
            
        if not self.proxies:
            return None
            
        # Get a random proxy
        proxy = random.choice(self.proxies)
        if not proxy:
            return None
            
        # Extract components for proper authentication
        username = proxy.get('username')
        password = proxy.get('password')
        ip = proxy.get('ip')
        port = proxy.get('port')
        
        if not all([username, password, ip, port]):
            return None
            
        # Format the server URL without embedding credentials (crawl4ai handles them separately)
        server = f"http://{ip}:{port}"
        
        # Track proxy usage for statistics
        proxy_id = f"{ip}:{port}"
        if proxy_id in self.proxy_usage:
            self.proxy_usage[proxy_id] += 1
        else:
            self.proxy_usage[proxy_id] = 1
        
        # Print usage count for this proxy
        usage_count = self.proxy_usage[proxy_id]
        print(f"  - Using proxy {proxy_id} (used {usage_count} times)")
        
        # Create an object with separate server, username and password attributes
        return ProxyConfig(server=server, username=username, password=password)


    def print_proxy_stats(self):
        """Print statistics about proxy usage during the crawl"""
        print("\nProxy usage statistics:")
        print(f"Total proxies available: {self.available_proxies}")
        print(f"Unique proxies used: {len(self.proxy_usage)}")
        
        if self.proxy_usage:
            print("\nProxy usage breakdown:")
            sorted_usage = sorted(self.proxy_usage.items(), key=lambda x: x[1], reverse=True)
            for proxy_id, count in sorted_usage:
                print(f"  - {proxy_id}: used {count} times")
        else:
            print("No proxies were used in this session")


if __name__ == "__main__":
    # This is a test key linked to spatruno@events.com
    tester = WebshareProxies(api_key="e4zerlmrq7pkkcjd16hyvx85ywnl71c7wobni9i0")
    sample_proxy = tester.get_proxy()
    print(sample_proxy)
