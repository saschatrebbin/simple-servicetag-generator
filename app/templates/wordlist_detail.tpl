% include('partials/header.tpl', title=meta['name'], page_class='help-page catalogue')
<main>
    <nav>
        <a href="/v2/wordlists.html">All word lists</a>
        <a href="/v2/wordlists/help.html">Word list API help</a>
    </nav>
    <h1>{{meta['name']}}</h1>
    <p>{{meta['description']}}</p>
    <dl>
        <dt>ID</dt><dd><code>{{meta['id']}}</code></dd>
        <dt>Language</dt><dd>{{{'en': 'English', 'de': 'German'}.get(meta['language'], meta['language'])}}</dd>
        <dt>Version</dt><dd>{{meta['version']}}</dd>
        <dt>Entries</dt><dd>{{meta['size']}}</dd>
        <dt>ASCII only</dt><dd>{{'Yes' if meta['ascii_only'] else 'No'}}</dd>
% if meta['derived_from']:
        <dt>Derived from</dt>
        <dd><a href="/v2/wordlists/{{meta['derived_from']}}.html">{{meta['derived_from']}}</a></dd>
% end
    </dl>
    <nav aria-label="Other word list formats">
% for ext in ('json', 'xml', 'csv', 'txt'):
        <a href="/v2/wordlists/{{meta['id']}}.{{ext}}">{{ext.upper()}}</a>
% end
    </nav>
    <p>When saving TXT or CSV files, keep the <a href="#credits">source and licence information</a>
       separately and include it when sharing the data.</p>
    <table aria-label="Character mapping">
        <thead>
            <tr><th scope="col">Symbol</th><th scope="col">Word</th></tr>
        </thead>
        <tbody>
% for entry in data:
            <tr>
                <th scope="row">{{entry['symbol']}}</th>
                <td lang="{{meta['language']}}">{{entry['word']}}</td>
            </tr>
% end
        </tbody>
    </table>
    <h2 id="credits">Source and licence information</h2>
    <ul>
% for key, label in (('source', 'Original source'), ('attribution', 'Contributor history'), ('license', 'Licence')):
% if meta[key] and meta[key].startswith('https://'):
        <li><a href="{{meta[key]}}">{{label}}</a></li>
% end
% end
    </ul>
% if meta['changes']:
    <p>{{meta['changes']}}</p>
% end
</main>
% include('partials/footer.tpl')
