// 모바일 공통 메뉴 열기 및 닫기
document.querySelectorAll(".site-header").forEach(function (header) {

    const menuToggle = header.querySelector(".menu-toggle");
    const mainNav = header.querySelector(".main-nav");

    // 모바일 메뉴가 없는 레이아웃은 제외
    if (!menuToggle || !mainNav) {
        return;
    }

    // 모바일 메뉴 열기 및 닫기
    menuToggle.addEventListener("click", function () {

        const isOpen = header.classList.toggle("is-menu-open");

        menuToggle.setAttribute("aria-expanded", isOpen);
        menuToggle.setAttribute(
            "aria-label",
            isOpen ? "메뉴 닫기" : "메뉴 열기"
        );
    });

    // 모바일 메뉴 닫기
    function closeMenu() {
        header.classList.remove("is-menu-open");
        menuToggle.setAttribute("aria-expanded", "false");
        menuToggle.setAttribute("aria-label", "메뉴 열기");
    }

    // 메뉴 외부 클릭 시 닫기
    document.addEventListener("click", function (event) {
        if (!header.contains(event.target)) {
            closeMenu();
        }
    });

    // ESC 입력 시 닫기
    document.addEventListener("keydown", function (event) {
        if (event.key === "Escape" &&
            header.classList.contains("is-menu-open")) {
            closeMenu();
            menuToggle.focus();
        }
    });

    // PC 화면으로 전환 시 모바일 메뉴 초기화
    window.addEventListener("resize", function () {
        if (window.innerWidth > 900) {
            closeMenu();
        }
    });
});