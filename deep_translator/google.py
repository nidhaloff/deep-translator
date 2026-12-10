"""
google translator API
"""

__copyright__ = "Copyright (C) 2020 Nidhal Baccouri"

from typing import List, Optional

import requests
from bs4 import BeautifulSoup

from deep_translator.base import BaseTranslator
from deep_translator.constants import BASE_URLS
from deep_translator.exceptions import (
    RequestError,
    TooManyRequests,
    TranslationNotFound,
)
from deep_translator.validate import is_empty, is_input_valid, request_failed

# other common spellings of Chinese language codes
CHINESE_ALIASES = {
    "zh-tw": "zh-TW",
    "zh-hant": "zh-TW",
    "zh-cn": "zh-CN",
    "zh-hans": "zh-CN",
}


class GoogleTranslator(BaseTranslator):
    """
    class that wraps functions, which use Google Translate under the hood to translate text(s)
    """

    def __init__(
        self,
        source: str = "auto",
        target: str = "en",
        proxies: Optional[dict] = None,
        **kwargs
    ):
        """
        @param source: source language to translate from
        @param target: target language to translate to
        """
        self.proxies = proxies
        if source:
            source = CHINESE_ALIASES.get(source.lower(), source)
        if target:
            target = CHINESE_ALIASES.get(target.lower(), target)

        super().__init__(
            base_url=BASE_URLS.get("GOOGLE_TRANSLATE"),
            source=source,
            target=target,
            element_tag="div",
            element_query={"class": "t0"},
            payload_key="q",  # key of text in the url
            **kwargs
        )

        self._alt_element_query = {"class": "result-container"}

    def _request(self, text: str, source: str) -> str:
        """
        send one request to Google and read the result
        """
        params = dict(self._url_params)
        params["tl"] = self._target
        params["sl"] = source
        params[self.payload_key] = text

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

        return element.get_text(strip=True)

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

        result = self._request(text, self._source)

        # Traditional Chinese came back unchanged: let Google detect it
        if (
            result == text
            and self._source == "zh-TW"
            and self._target != "zh-CN"
        ):
            result = self._request(text, "auto")

        return result

    def translate_file(self, path: str, **kwargs) -> str:
        """
        translate directly from file
        @param path: path to the target file
        @type path: str
        @param kwargs: additional args
        @return: str
        """
        return self._translate_file(path, **kwargs)

    def translate_batch(self, batch: List[str], **kwargs) -> List[str]:
        """
        translate a list of texts
        @param batch: list of texts you want to translate
        @return: list of translations
        """
        return self._translate_batch(batch, **kwargs)
