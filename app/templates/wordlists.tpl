% include('partials/header.tpl', title='Available word lists', page_class='help-page catalogue')
<main>
    <nav><a href="/v2/wordlists/help.html">Word list API help</a></nav>
    <h1>Available word lists</h1>
    <p>Select a list to see its complete character mapping and source information.</p>
    <table aria-label="Available word lists">
        <thead>
            <tr>
                <th scope="col">Word list</th>
                <th scope="col">Language</th>
                <th scope="col">Entries</th>
                <th scope="col">ASCII only</th>
            </tr>
        </thead>
        <tbody>
% for item in data:
            <tr>
                <th scope="row">
                    <a href="/v2/wordlists/{{item['id']}}.html">{{item['name']}}</a>
% if item['id'] == meta['default']:
                    (default)
% end
                </th>
                <td>{{{'en': 'English', 'de': 'German'}.get(item['language'], item['language'])}}</td>
                <td>{{item['size']}}</td>
                <td>{{'Yes' if item['ascii_only'] else 'No'}}</td>
            </tr>
% end
        </tbody>
    </table>
    <nav aria-label="Other catalogue formats">
% for ext in ('json', 'xml', 'csv', 'txt'):
        <a href="/v2/wordlists.{{ext}}">{{ext.upper()}}</a>
% end
    </nav>
</main>
% include('partials/footer.tpl')
