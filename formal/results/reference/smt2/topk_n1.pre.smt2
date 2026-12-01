; For any 1 integer distances and every legal k, selection equals lexicographic rank<k
; expected: sat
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
(check-sat)
