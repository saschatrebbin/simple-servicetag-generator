% multiple = meta['count'] > 1
% title = 'Generated Passwords' if multiple else 'Generated Password'
% include('partials/header.tpl', title=title, page_class='password-page')
    <h1>{{title}}</h1>
    <p class="meta">Word list: {{meta['wordlist']}}</p>
% if multiple:
    <p class="meta">{{meta['count']}} passwords</p>
% end
% for i, item in enumerate(data):
    <div class="password-row">
        <div class="password" id="password-{{i}}">{{item['password']}}</div>
        % include('partials/copy_button.tpl', action='password', index=i, label='Copy', subject='password')
    </div>
% end
% if multiple:
    % include('partials/copy_button.tpl', action='password', index=None)
% end
% include('partials/clipboard.tpl')
% include('partials/footer.tpl')
