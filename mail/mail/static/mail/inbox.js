document.addEventListener('DOMContentLoaded', function () {
    // Navegação entre caixas e composição
    document.querySelector('#inbox').addEventListener('click', () => load_mailbox('inbox'));
    document.querySelector('#sent').addEventListener('click', () => load_mailbox('sent'));
    document.querySelector('#archived').addEventListener('click', () => load_mailbox('archive'));
    document.querySelector('#compose').addEventListener('click', compose_email);

    // Envio do formulário de e-mail
    document.querySelector('#compose-form').addEventListener('submit', send_email);

    // Caixa de entrada padrão ao carregar
    load_mailbox('inbox');
});

function compose_email(prefill = {}) {
    document.querySelector('#emails-view').style.display = 'none';
    document.querySelector('#email-view').style.display = 'none';
    document.querySelector('#compose-view').style.display = 'block';

    const recipientsInput = document.querySelector('#compose-recipients');
    const subjectInput = document.querySelector('#compose-subject');
    const bodyInput = document.querySelector('#compose-body');

    recipientsInput.value = prefill.recipients || '';
    subjectInput.value = prefill.subject || '';
    bodyInput.value = prefill.body || '';
}

function send_email(event) {
    event.preventDefault();

    const recipients = document.querySelector('#compose-recipients').value.trim();
    const subject = document.querySelector('#compose-subject').value.trim();
    const body = document.querySelector('#compose-body').value;

    fetch('/emails', {
        method: 'POST',
        body: JSON.stringify({ recipients, subject, body })
    })
    .then(async response => {
        const data = await response.json();
        if (!response.ok) {
            alert(data.error || 'Erro ao enviar e-mail.');
            return null;
        }
        return data;
    })
    .then(result => {
        if (result) {
            load_mailbox('sent');
        }
    });
}

function load_mailbox(mailbox) {
    document.querySelector('#emails-view').style.display = 'block';
    document.querySelector('#compose-view').style.display = 'none';
    document.querySelector('#email-view').style.display = 'none';

    const emailsView = document.querySelector('#emails-view');
    emailsView.innerHTML = `<h3>${mailbox.charAt(0).toUpperCase() + mailbox.slice(1)}</h3>`;

    fetch(`/emails/${mailbox}`)
    .then(response => response.json())
    .then(emails => {
        if (!Array.isArray(emails) || emails.length === 0) {
            const empty = document.createElement('p');
            empty.textContent = 'No emails in this mailbox.';
            emailsView.appendChild(empty);
            return;
        }

        emails.forEach(email => {
            const item = document.createElement('div');
            item.className = 'email-item';
            item.style.border = '1px solid #ccc';
            item.style.padding = '10px 14px';
            item.style.marginBottom = '8px';
            item.style.cursor = 'pointer';
            item.style.display = 'flex';
            item.style.justifyContent = 'space-between';
            item.style.alignItems = 'center';
            item.style.backgroundColor = email.read ? '#e9ecef' : '#ffffff';

            const left = document.createElement('div');
            const sender = document.createElement('strong');
            sender.textContent = mailbox === 'sent' ? email.recipients.join(', ') : email.sender;

            const subject = document.createElement('span');
            subject.textContent = ` — ${email.subject}`;
            subject.style.marginLeft = '8px';

            left.appendChild(sender);
            left.appendChild(subject);

            const timestamp = document.createElement('small');
            timestamp.textContent = email.timestamp;
            timestamp.style.color = '#555';

            item.appendChild(left);
            item.appendChild(timestamp);

            item.addEventListener('click', () => view_email(email.id, mailbox));
            emailsView.appendChild(item);
        });
    });
}

function view_email(email_id, mailbox) {
    document.querySelector('#emails-view').style.display = 'none';
    document.querySelector('#compose-view').style.display = 'none';

    const emailView = document.querySelector('#email-view');
    emailView.style.display = 'block';
    emailView.innerHTML = '';

    // Marca como lido
    fetch(`/emails/${email_id}`, {
        method: 'PUT',
        body: JSON.stringify({ read: true })
    });

    fetch(`/emails/${email_id}`)
    .then(response => response.json())
    .then(email => {
        if (email.error) {
            emailView.textContent = email.error;
            return;
        }

        const header = document.createElement('div');
        header.innerHTML = `
            <p><strong>From:</strong> ${email.sender}</p>
            <p><strong>To:</strong> ${email.recipients.join(', ')}</p>
            <p><strong>Subject:</strong> ${email.subject}</p>
            <p><strong>Timestamp:</strong> ${email.timestamp}</p>
        `;

        const actions = document.createElement('div');
        actions.style.marginBottom = '12px';

        // Botão Responder
        const replyBtn = document.createElement('button');
        replyBtn.className = 'btn btn-sm btn-outline-primary mr-2';
        replyBtn.textContent = 'Reply';
        replyBtn.addEventListener('click', () => {
            const subject = email.subject.startsWith('Re:')
                ? email.subject
                : `Re: ${email.subject}`;
            const quote = `\n\nOn ${email.timestamp} ${email.sender} wrote:\n${email.body}`;
            compose_email({
                recipients: email.sender,
                subject,
                body: quote
            });
        });
        actions.appendChild(replyBtn);

        // Arquivar / Desarquivar (não aparece em Sent)
        if (mailbox !== 'sent') {
            const archiveBtn = document.createElement('button');
            archiveBtn.className = 'btn btn-sm btn-outline-secondary';
            archiveBtn.textContent = email.archived ? 'Unarchive' : 'Archive';
            archiveBtn.addEventListener('click', () => {
                fetch(`/emails/${email.id}`, {
                    method: 'PUT',
                    body: JSON.stringify({ archived: !email.archived })
                })
                .then(() => load_mailbox('inbox'));
            });
            actions.appendChild(archiveBtn);
        }

        const hr = document.createElement('hr');
        const body = document.createElement('p');
        body.style.whiteSpace = 'pre-line';
        body.textContent = email.body;

        emailView.appendChild(header);
        emailView.appendChild(actions);
        emailView.appendChild(hr);
        emailView.appendChild(body);
    });
}
