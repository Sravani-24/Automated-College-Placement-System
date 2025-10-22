// Dark Mode Toggle Functionality
class DarkModeToggle {
    constructor() {
        this.theme = localStorage.getItem('theme') || 'light';
        this.init();
    }

    init() {
        this.createToggleButton();
        this.applyTheme();
        this.bindEvents();
    }

    createToggleButton() {
        // Remove existing toggle if it exists
        const existingToggle = document.querySelector('.theme-toggle');
        if (existingToggle) {
            existingToggle.remove();
        }

        // Create toggle button
        const toggle = document.createElement('button');
        toggle.className = 'theme-toggle';
        toggle.innerHTML = this.theme === 'dark' ? '☀️' : '🌙';
        toggle.setAttribute('title', `Switch to ${this.theme === 'dark' ? 'light' : 'dark'} mode`);
        toggle.setAttribute('aria-label', `Switch to ${this.theme === 'dark' ? 'light' : 'dark'} mode`);
        
        document.body.appendChild(toggle);
        this.toggleButton = toggle;
    }

    bindEvents() {
        this.toggleButton.addEventListener('click', () => {
            this.toggleTheme();
        });

        // Listen for system theme changes
        if (window.matchMedia) {
            window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', (e) => {
                if (!localStorage.getItem('theme')) {
                    this.theme = e.matches ? 'dark' : 'light';
                    this.applyTheme();
                }
            });
        }
    }

    toggleTheme() {
        this.theme = this.theme === 'dark' ? 'light' : 'dark';
        this.applyTheme();
        this.saveTheme();
    }

    applyTheme() {
        document.documentElement.setAttribute('data-theme', this.theme);
        
        if (this.toggleButton) {
            this.toggleButton.innerHTML = this.theme === 'dark' ? '☀️' : '🌙';
            this.toggleButton.setAttribute('title', `Switch to ${this.theme === 'dark' ? 'light' : 'dark'} mode`);
        }

        // Update meta theme-color for mobile browsers
        let metaThemeColor = document.querySelector('meta[name="theme-color"]');
        if (!metaThemeColor) {
            metaThemeColor = document.createElement('meta');
            metaThemeColor.name = 'theme-color';
            document.head.appendChild(metaThemeColor);
        }
        metaThemeColor.content = this.theme === 'dark' ? '#1a1a1a' : '#ffffff';

        // Trigger custom event for other components
        window.dispatchEvent(new CustomEvent('themeChanged', {
            detail: { theme: this.theme }
        }));
    }

    saveTheme() {
        localStorage.setItem('theme', this.theme);
    }

    getTheme() {
        return this.theme;
    }

    setTheme(theme) {
        if (theme === 'dark' || theme === 'light') {
            this.theme = theme;
            this.applyTheme();
            this.saveTheme();
        }
    }
}

// Initialize dark mode toggle when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    window.darkModeToggle = new DarkModeToggle();
});

// Export for use in other scripts
window.DarkModeToggle = DarkModeToggle;






