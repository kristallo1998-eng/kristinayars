// Catalog Navigation Script
// Handles menu clicks to show catalog on separate pages

(function() {
    // Main catalog toggle button in mobile menu
    var navCatalogToggle = document.getElementById('nav-catalog-toggle');
    if (navCatalogToggle) {
        navCatalogToggle.dataset.bound = '1';
        navCatalogToggle.addEventListener('click', function(e) {
            e.preventDefault();
            e.stopPropagation();
            // On mobile: navigate to #catalog to show catalog page
            if (window.innerWidth <= 760) {
                window.location.href = window.location.pathname + '#catalog';
                return;
            }
            // On desktop: scroll to catalog section
            var catEl = document.getElementById('catalog');
            if (catEl) {
                catEl.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }
        });
    }
    
    // Sub-items under categories (nav-subitem[data-nav-cat])
    // FIX: Removed click handler that was preventing native href navigation
    // The href attributes on the buttons now handle navigation natively
    // (CSP blocks JavaScript location.href but allows HTML href links)
    
    // Initialize after page load
    setTimeout(function() {
        // Ensure catalog section is visible if #catalog hash is present
        var hash = window.location.hash;
        if (hash === '#catalog') {
            var catalogSection = document.getElementById('catalog');
            if (catalogSection) {
                catalogSection.style.display = 'block';
                document.body.classList.add('catalog-view');
            }
        }
    }, 500);
})();
