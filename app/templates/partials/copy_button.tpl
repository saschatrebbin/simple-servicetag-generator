% if index is None:
    <button type="button" class="copy-btn copy-all" hidden data-copy="{{action}}">Copy all</button>
% else:
    <button type="button" class="copy-btn" hidden data-copy="{{action}}" data-index="{{index}}"
            aria-label="{{label}} {{subject}} {{index + 1}}">{{label}}</button>
% end
    <span class="copy-feedback" role="status"></span>
