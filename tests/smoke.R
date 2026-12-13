pin <- readLines("DDESONN.version")
if (as.character(packageVersion("DDESONN")) != pin) {
  stop("Install DDESONN ", pin, " before running this project")
}
source("R/toy_model.R")
d <- read.csv(commandArgs(trailingOnly = TRUE)[1])
stopifnot(nrow(d) == 100L, identical(d$hour, 0:99))
train <- d[1:80, ]
holdout <- d[81:100, c("amount_cents", "interbank")]
p <- score_toy(train, holdout)
stopifnot(length(p) == 20L, all(is.finite(p)), all(p >= 0 & p <= 1),
          length(unique(p)) > 1L, isTRUE(all.equal(p, score_toy(train, holdout))))
message("DDESONN ", pin, " passed with 20 reproducible holdout scores")
