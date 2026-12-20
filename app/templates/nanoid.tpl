% count = meta['count']
% title = 'Generated Nano IDs' if count > 1 else 'Generated Nano ID'
% include('partials/header.tpl', title=title, page_class='nanoid')
    <h1>{{title}}</h1>
    <p class="meta">
        {{count}} ID{{'s' if count > 1 else ''}} &nbsp;|&nbsp;
        Length: {{meta['length']}} &nbsp;|&nbsp;
        Alphabet size: {{meta['alphabet_size']}}
    </p>
% if count == 1:
    <div class="single-box"><div class="id-value" id="id-0">{{data[0]['id']}}</div></div>
    % include('partials/copy_button.tpl', action='nano', index=0, label='Copy', subject='Nano ID')
% else:
    <ul class="id-list">
% for i, item in enumerate(data):
        <li><span class="id-value" id="id-{{i}}">{{item['id']}}</span>
            % include('partials/copy_button.tpl', action='nano', index=i, label='Copy', subject='Nano ID')
        </li>
% end
    </ul>
    % include('partials/copy_button.tpl', action='nano', index=None)
% end
% include('partials/clipboard.tpl')
% include('partials/footer.tpl')
