/*****************************************************************************
  RBC storage duration and biochemical recurrence after radical prostatectomy
  Data: Data/Blood Storage.csv (316 men; Cata et al., Mayo Clin Proc 2011;86:120-127)

  Corrections (December 2026):
  - Event coding is stated once and checked: in this file Censor = 1 means
    CENSORED and Censor = 0 means RECURRENCE. The results first reported in the
    README (HR 1.168 / 1.045, log-rank p = 0.7221) are what you get when that
    coding is reversed, i.e. they modelled time to censoring. This program uses
    Censor(1) as the censored value directly.
  - Biopsy Gleason group (bGS) is categorical, not a 1-2-3 number, and
    preoperative PSA enters on the log2 scale (it is strongly right-skewed).
  - Proportional hazards are checked (ASSESS PH).
  - The forest plot uses PHREG's own HazardRatios table; the old code built its
    labels from the rounded estimate, so both groups were labelled "0".
  - Relative file path; the NONOTES/NOSOURCE options and the invalid
    PROC OPTIONS DATA= step are removed so the log shows what ran.
  Lives in SAS/; run with the repository folder (not SAS/) as the working
  directory, so that Data/ is found (in SAS
  OnDemand, upload the folder and change the path in FILENAME below).
*****************************************************************************/

options validvarname=any;
filename blood "Data/Blood Storage.csv" encoding="utf-8";

proc import out=prostate_raw datafile=blood dbms=csv replace;
    getnames=yes;
    guessingrows=max;
run;

data prostate;
    set prostate_raw;
    rbc_group = "RBC Age Group"n;
    log2_psa  = log2(PreopPSA);
    label rbc_group = "RBC storage-age group"
          log2_psa  = "Preoperative PSA (log2 ng/mL)";
run;

/* Check the event coding: Recurrence = 1 must match Censor = 0 */
proc freq data=prostate;
    tables Recurrence*Censor / norow nocol nopercent;
    title "Event coding check (Recurrence = 1 should pair with Censor = 0)";
run;

proc format;
    value RBCAgeFmt
        1 = 'Younger (<=13 days)'
        2 = 'Middle (13-18 days)'
        3 = 'Older (>=18 days)';
    value bGSFmt
        1 = 'Gleason 0-6'
        2 = 'Gleason 7'
        3 = 'Gleason 8-10';
run;

/* Descriptive statistics */
proc means data=prostate n nmiss mean std median min max maxdec=2;
    class rbc_group;
    format rbc_group RBCAgeFmt.;
    var Age PreopPSA Units TimeToRecurrence;
    title "Patient characteristics by RBC storage-age group";
run;

/* Kaplan-Meier curves and log-rank test */
proc lifetest data=prostate plots=survival(cb=hw test atrisk) timelist=60;
    format rbc_group RBCAgeFmt.;
    time TimeToRecurrence*Censor(1);   /* Censor = 1 is censored */
    strata rbc_group / test=logrank;
    title "Recurrence-free survival by RBC storage-age group";
run;

/* Primary Cox model */
ods output HazardRatios=hr_primary;
proc phreg data=prostate;
    class rbc_group(ref=first) bGS(ref=first) / param=ref;
    format rbc_group RBCAgeFmt. bGS bGSFmt.;
    model TimeToRecurrence*Censor(1) = rbc_group Age log2_psa bGS / risklimits;
    hazardratio rbc_group / diff=ref;
    assess ph / resample seed=2026;
    title "Primary Cox model: storage-age group adjusted for age, log2 PSA, biopsy Gleason";
run;

/* Sensitivity model: add clinical T stage and number of units transfused */
proc phreg data=prostate;
    class rbc_group(ref=first) bGS(ref=first) "T Stage"n(ref=first) / param=ref;
    format rbc_group RBCAgeFmt. bGS bGSFmt.;
    model TimeToRecurrence*Censor(1) = rbc_group Age log2_psa bGS "T Stage"n Units / risklimits;
    hazardratio rbc_group / diff=ref;
    title "Sensitivity model: + clinical T stage and units transfused";
run;

/* Trend: median storage age of the group, per 5 days */
data prostate_trend;
    set prostate;
    rbc_age_5d = "Median RBC Age"n / 5;
run;
proc phreg data=prostate_trend;
    class bGS(ref=first) / param=ref;
    model TimeToRecurrence*Censor(1) = rbc_age_5d Age log2_psa bGS / risklimits;
    title "Trend: hazard ratio per 5 days of median RBC storage age";
run;

/* Forest plot of the storage-age hazard ratios from the primary model */
proc sgplot data=hr_primary noautolegend;
    scatter y=Description x=HazardRatio / xerrorlower=WaldLower xerrorupper=WaldUpper
            markerattrs=(symbol=circlefilled);
    refline 1 / axis=x lineattrs=(pattern=dash);
    xaxis type=log logbase=2 label="Hazard ratio for recurrence (95% CI)";
    yaxis display=(nolabel) discreteorder=data;
    title "RBC storage-age group vs younger blood (primary model)";
run;

title;
