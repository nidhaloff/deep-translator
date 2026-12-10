    def translate(self, text: str, **kwargs) -> str:
        """
        function to translate a text
        @param text: desired text to translate
        @return: str: translated text
        """
        is_input_valid(text, max_chars=5000)
        text = text.strip()
        if self._same_source_target() or is_empty(text):
            return text

        # work on a copy so one call doesn't affect another
        params = dict(self._url_params)
        params["tl"] = self._target
        params["sl"] = self._source
        if self.payload_key:
            params[self.payload_key] = text

        while True:
            response = requests.get(
                self._base_url,
                params=params,
                proxies=self.proxies,
                timeout=10,
            )
            if response.status_code == 429:
                raise TooManyRequests()
            if request_failed(status_code=response.status_code):
                raise RequestError()

            soup = BeautifulSoup(response.text, "html.parser")
            element = soup.find(
                self._element_tag, self._element_query
            ) or soup.find(self._element_tag, self._alt_element_query)
            if not element:
                raise TranslationNotFound(text)

            result = element.get_text(strip=True)
            # if unchanged, retry once without "hl"
            if result == text and "hl" in params:
                del params["hl"]
                continue
            return result
