# SPRINT-Rail against a model of a controller's rules: fixed before the test

*   **Written:** 2026-12-26, before any problem below was built. Practice used the 39 Indian problems of the 25 December test.
*   **This is not a comparison with real controllers.** No public record of their decisions was found.
*   **SPRINT-Rail:** the frozen version of 25 December, unchanged. 10 s, one core, two solver seeds.
*   **Controller rules (model):** trains are drawn on the chart one after another, highest class first, then by departure, each on the way with the
    earliest arrival. Classes: 1 Rajdhani, Shatabdi, Duronto; 2 superfast, mail, express; 3 passenger, MEMU, DEMU; 4 goods. A passenger train held
    for more than 30 minutes moves up one class, up to 10 rounds, and the best chart counts.
    Source of the order and the 30 minutes: http://trainguard.in/operating-discilpine/ (same order at https://m.indiarailinfo.com/faq/post/467,
    which names the Operating Manual). The official PDFs could not be opened. The published limit is per crossing on single lines; here it is
    the total wait, on all lines.
*   **First come, first served:** the same chart, by departure alone.
*   Of 12 variants these two did best in practice in their group (class order, departure order). Both know every delay in advance and make no mistakes, which favours them.
*   **Problems:** 9 lines with delay seeds 61, 62 (real delays of one day) and 63, 64 (also 3 trains standing 60 minutes); 6 networks, new samples
    net4, net5, net6, delay seed 65 (3 trains standing 60 minutes). 54 problems.
*   **Better means:** less total lateness than **both** rules, on lines and on networks, 95 % interval below zero (mean log ratio per place, bootstrap).
*   **Always reported:** lateness per train class, because a controller protects the top trains and SPRINT-Rail treats all trains alike.
