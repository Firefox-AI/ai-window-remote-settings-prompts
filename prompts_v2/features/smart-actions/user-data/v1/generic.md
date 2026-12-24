{#local_actions}Buttons the browser already offers:
{local_actions}
{/local_actions}
{#time}It's now {time}.
{/time}Current page: {title}
URL: {url}{#page_text}

Page text, between <page> and </page>:
<page>
{page_text|10000}
</page>{/page_text}{#page_anchors}

Section links on this page:
{page_anchors|10}{/page_anchors}{#page_facts}

What the browser read from the page's metadata:
{page_facts}{/page_facts}{#page_metadata}

Metadata the page declares about itself, which may be incomplete or wrong, between <metadata> and </metadata>:
<metadata>
{page_metadata|4000}
</metadata>{/page_metadata}{#open_tabs}

Other open tabs, only use them if they relate to this page:
{open_tabs|5}{/open_tabs}