; For any 2 integer distances and every legal k, selection equals lexicographic rank<k
; expected: sat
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
(check-sat)
