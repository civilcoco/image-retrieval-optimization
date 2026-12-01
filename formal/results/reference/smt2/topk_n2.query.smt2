; For any 2 integer distances and every legal k, selection equals lexicographic rank<k
; expected: unsat
(set-option :timeout 30000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun k_2 () Int)
(declare-fun threshold_2 () Int)
(declare-fun d_2_1 () Int)
(declare-fun d_2_0 () Int)
(assert
 (>= k_2 1))
(assert
 (<= k_2 2))
(assert
 (let ((?x7 (+ (ite (< d_2_0 threshold_2) 1 0) (ite (< d_2_1 threshold_2) 1 0))))
 (< ?x7 k_2)))
(assert
 (let (($x29245 (= d_2_1 threshold_2)))
 (let ((?x29651 (ite $x29245 1 0)))
 (let (($x38 (= d_2_0 threshold_2)))
 (let ((?x31 (ite $x38 1 0)))
 (let ((?x7 (+ (ite (< d_2_0 threshold_2) 1 0) (ite (< d_2_1 threshold_2) 1 0))))
 (<= k_2 (+ ?x7 (+ ?x31 ?x29651)))))))))
(assert
 (let ((?x32092 (ite (or (< d_2_1 d_2_1) (and (= d_2_1 d_2_1) false)) 1 0)))
(let ((?x28286 (ite (or (< d_2_0 d_2_1) (and (= d_2_0 d_2_1) true)) 1 0)))
(let ((?x7 (+ (ite (< d_2_0 threshold_2) 1 0) (ite (< d_2_1 threshold_2) 1 0))))
(let ((?x25453 (- k_2 ?x7)))
(let (($x29245 (= d_2_1 threshold_2)))
(let (($x29656 (< d_2_1 threshold_2)))
(let (($x26913 (or $x29656 (and $x29245 (< (+ (ite (= d_2_0 threshold_2) 1 0)) ?x25453)))))
(let ((?x29877 (ite (or (< d_2_1 d_2_0) (and (= d_2_1 d_2_0) false)) 1 0)))
(let ((?x29795 (ite (or (< d_2_0 d_2_0) (and (= d_2_0 d_2_0) false)) 1 0)))
(let (($x32941 (< d_2_0 threshold_2)))
(let (($x104 (or $x32941 (and (= d_2_0 threshold_2) (< 0 ?x25453)))))
(or (and (distinct (+ (ite $x104 1 0) (ite $x26913 1 0)) k_2) true) (and (distinct $x104 (< (+ ?x29795 ?x29877) k_2)) true) (and (distinct $x26913 (< (+ ?x28286 ?x32092) k_2)) true))))))))))))))
(check-sat)
