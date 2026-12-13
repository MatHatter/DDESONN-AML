source("R/evaluate.R")
y <- c(1, 0, 1, 0)
m <- evaluate_binary(y, c(.9, .8, .4, .1), .8)
stopifnot(isTRUE(all.equal(unname(m), c(1,1,1,1, rep(.5,6), 5/6, 19/24, .75))))
ties <- evaluate_binary(y, rep(.1, 4), .5)
stopifnot(ties["average_precision"] == .5, ties["roc_auc"] == .5,
          is.na(ties["precision"]), ties["fn"] == 2)
