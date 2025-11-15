document.addEventListener('DOMContentLoaded', () => {
    const uploadBtn = document.getElementById('upload-btn');
    const modal = document.getElementById('upload-modal');
    const closeBtn = document.querySelector('.close');
    const postImages = document.querySelectorAll('.post-image');

    uploadBtn.addEventListener('click', () => {
        modal.style.display = 'block';
    });

    closeBtn.addEventListener('click', () => {
        modal.style.display = 'none';
    });

    window.addEventListener('click', (event) => {
        if (event.target === modal) {
            modal.style.display = 'none';
        }
    });

    postImages.forEach(image => {
        image.addEventListener('dblclick', (event) => {
            const likeForm = image.closest('.post').querySelector('.like-form');
            likeForm.submit();
        });
    });

    document.querySelectorAll('.heart-btn').forEach(button => {
        button.addEventListener('click', (event) => {
            event.preventDefault();
            const form = button.closest('form');
            fetch(form.action, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/x-www-form-urlencoded',
                },
                body: new URLSearchParams(new FormData(form))
            })
            .then(response => {
                if (response.ok) {
                    button.querySelector('i').classList.toggle('fas');
                    button.querySelector('i').classList.toggle('far');
                    button.querySelector('i').classList.add('liked');
                }
            });
        });
    });
	
	document.querySelectorAll('.post-image').forEach(image => {
        image.addEventListener('dblclick', function() {
            const likeForm = this.closest('.post').querySelector('.like-form');
            const heartIcon = likeForm.querySelector('i');
            heartIcon.classList.add('liked');
            likeForm.submit();
        });
    });
});
