% include('partials/header.tpl', title='API Help', lang='en', page_class='help-page')
<main>
    <h1>API Help</h1>
    <p>Browse the available functions and their usage information.</p>
    <ul class="help-overview">
% for entry in endpoints:
        <li class="help-entry">
            <h2><a href="{{entry['help']}}.html">{{entry['name']}}</a></h2>
            <p>{{entry['summary']}}</p>
            <p><strong>Route:</strong> <code>{{entry['method']}} {{entry['path']}}</code></p>
% if entry['aliases']:
            <p><strong>Alternative routes:</strong></p>
            <ul>
% for alias in entry['aliases']:
                <li><code>{{entry['method']}} {{alias}}</code></li>
% end
            </ul>
% end
        </li>
% end
    </ul>
</main>
% include('partials/footer.tpl')
