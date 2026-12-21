% multiple = meta['count'] > 1
% title = 'Generated Identifiers' if multiple else 'Generated Identifier'
% include('partials/header.tpl', title=title, page_class='identifier')
    <h1>{{title}}</h1>
    <p class="meta">Word list: {{meta['wordlist']}}</p>
% if multiple:
    <p class="meta">{{meta['count']}} identifiers</p>
% end
    <ul class="identifier-list">
% for i, item in enumerate(data):
        <li><span class="identifier-value" id="long-{{i}}">{{item['long']}}</span>
            (<span class="identifier-value" id="short-{{i}}">{{item['short']}}</span>)
            % for action, label in [('long', 'Copy long form'), ('short', 'Copy short form'), ('both', 'Copy both')]:
                % include('partials/copy_button.tpl', action=action, index=i, label=label, subject='for identifier')
            % end
        </li>
% end
    </ul>
% if multiple:
    % include('partials/copy_button.tpl', action='both', index=None)
% end
% include('partials/clipboard.tpl')
% include('partials/footer.tpl')
