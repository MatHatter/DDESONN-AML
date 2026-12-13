source("R/payment_metrics.R")
stopifnot(precision_floor(c(1,1,1,0,0),c(.9,.8,.7,.6,.5))==.7,
          is.na(precision_floor(c(1,0),c(.9,.9))),
          precision_floor(c(1,0,1,1),c(.9,.8,.7,.6))==.6)
