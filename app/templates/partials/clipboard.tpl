<script>
(() => {
    const buttons = document.querySelectorAll('button.copy-btn');

    function value(action, index) {
        if (action === 'both') {
            return value('long', index) + ' (' + value('short', index) + ')';
        }
        const prefix = action === 'nano' ? 'id' : action;
        return document.getElementById(prefix + '-' + index).textContent;
    }

    function copyText({copy, index}) {
        if (index !== undefined) return value(copy, index);
        // Follow the matching row actions in document order, excluding Copy all itself.
        const rows = [];
        for (const {dataset} of buttons) {
            if (dataset.copy === copy && dataset.index !== undefined) {
                rows.push(value(copy, dataset.index));
            }
        }
        return rows.join('\n');
    }

    for (const button of buttons) {
        const feedback = button.nextElementSibling;
        const label = button.textContent;
        let attempt = 0;
        let timer;

        function reset() {
            button.textContent = label;
            button.classList.remove('copy-success');
            feedback.classList.remove('copy-error');
            feedback.textContent = '';
        }

        button.addEventListener('click', async () => {
            // An earlier write can settle after a retry on this same button.
            const current = ++attempt;
            clearTimeout(timer);
            reset();
            try {
                const clipboard = navigator.clipboard;
                if (!clipboard || typeof clipboard.writeText !== 'function') {
                    throw new Error('Clipboard unavailable');
                }
                await clipboard.writeText(copyText(button.dataset));
            } catch {
                if (current !== attempt) return;
                feedback.classList.add('copy-error');
                feedback.textContent = 'Could not copy. Please select and copy the value manually.';
                return;
            }
            if (current !== attempt) return;
            button.classList.add('copy-success');
            button.textContent = feedback.textContent = 'Copied!';
            timer = setTimeout(reset, 2000);
        });
        button.hidden = false;
    }
})();
</script>
