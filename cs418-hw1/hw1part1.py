import pandas as pd
import numpy as np

# 2% credit
def extract_hour(time):
    """
    Extracts hour information from military time
    
    Args: 
        time (float64): series of time given in military format.  
          Takes on values in 0.0-2359.0 due to float64 representation.
    
    Returns:
        array (float64): series of input dimension with hour information.  
          Should only take on integer values in 0-23
    """
    t = pd.Series(time).astype(float)
    hours = (t // 100).astype(float)
    hours = hours.where((hours >= 0) & (hours <= 23), np.nan) #Check valid time range and set invalid to NaN
    return hours

# 2% credit
def extract_mins(time):
    """
    Extracts minute information from military time
    
    Args: 
        time (float64): series of time given in military format.  
          Takes on values in 0.0-2359.0 due to float64 representation.
    
    Returns:
        array (float64): series of input dimension with minute information.  
          Should only take on integer values in 0-59
    """
    t = pd.Series(time).astype(float)
    mins = (t % 100).astype(float)
    mins = mins.where((t >= 0) & (t <= 2359) & (mins <= 59), np.nan)
    return mins

# 2% credit
def convert_to_minofday(time):
    """
    Converts HH:MM:SS time to minute of day
    
    Args:
        time: series of time given as strings in HH:MM:SS format.  
          
    
    Returns:
        array (float64): series of input dimension with minute of day
    
    Example: 13:03 is converted to 783.0
    """
    t = pd.Series(time, dtype="string")
    parts = t.str.split(":", expand=True)

    hours = parts[0].astype(float)
    mins  = parts[1].astype(float)
    if parts.shape[1] > 2:
        secs = parts[2].fillna("0").astype(float)
    else:
        secs = 0.0

    minute_of_day = (hours * 60) + mins 

    valid = ((hours >= 0) & (hours <= 23) &(mins  >= 0) & (mins  <= 59) & (secs  >= 0) & (secs  <= 59))
    minute_of_day = minute_of_day.where(valid, np.nan)

    return minute_of_day
   

   
    

# 3%credit
def assigned_scheduled_times(arrival_times, scheduled_times):
    """
    Calculates delay times y - x
    
    Args:
        arrival_times: series of scheduled times 
        scheduled_times: series of actual arrival times
    
    Returns:
        arrival_scheduled_times: pandas dataframe with two columns viz., arrival times and corresponding scheduled time
    """

    rows = []
    for arrival in arrival_times:
        diffs = (scheduled_times - arrival).abs()
        idx = diffs.idxmin()
        scheduled = scheduled_times.loc[idx]
        rows.append({"Arrival Times": arrival, "Scheduled Times": scheduled})

    assigned_scheduled = pd.DataFrame(rows, columns=["Arrival Times", "Scheduled Times"])
    return assigned_scheduled.astype({"Arrival Times": "int64", "Scheduled Times": "int64"})


# 3% credit
def calc_delay(assigned_scheduled_times):
    """
    Calculates delay times y - x
    
    Args:
        assigned_scheduled_times: pandas dataframe with two columns viz., arrival times and corresponding scheduled time
    
    Returns: 
        pandas series of input dimension with delay time
    """
    sched_raw  = assigned_scheduled_times.iloc[:, 0]
    actual_raw = assigned_scheduled_times.iloc[:, 1]

    sched_hours = extract_hour(sched_raw)
    sched_mins  = extract_mins(sched_raw)
    actual_hours = extract_hour(actual_raw)
    actual_mins  = extract_mins(actual_raw)

    scheduled_min = (sched_hours * 60 + sched_mins).astype(float)
    actual_min    = (actual_hours * 60 + actual_mins).astype(float)

    valid = scheduled_min.notna() & actual_min.notna()
    delays = (actual_min - scheduled_min).where(valid, np.nan)

    return delays