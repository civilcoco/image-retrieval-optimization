; For any 1 integer distances and every legal k, selection equals lexicographic rank<k
; expected: unsat
(set-option :timeout 30000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun k_1 () Int)
(declare-fun threshold_1 () Int)
(declare-fun d_1_0 () Int)
(assert
 (>= k_1 1))
(assert
 (<= k_1 1))
(assert
 (let ((?x32402 (+ (ite (< d_1_0 threshold_1) 1 0))))
 (< ?x32402 k_1)))
(assert
 (let ((?x32402 (+ (ite (< d_1_0 threshold_1) 1 0))))
 (<= k_1 (+ ?x32402 (+ (ite (= d_1_0 threshold_1) 1 0))))))
(assert
 (let ((?x190 (ite (or (< d_1_0 d_1_0) (and (= d_1_0 d_1_0) false)) 1 0)))
(let (($x20934 (= d_1_0 threshold_1)))
(let (($x9 (and $x20934 (< 0 (- k_1 (+ (ite (< d_1_0 threshold_1) 1 0)))))))
(let (($x32947 (< d_1_0 threshold_1)))
(let (($x46 (or $x32947 $x9)))
(or (and (distinct (+ (ite $x46 1 0)) k_1) true) (and (distinct $x46 (< (+ ?x190) k_1)) true))))))))
(check-sat)
