# -*- coding: UTF-8 -*-
import json
import sys
import argparse
import datetime
import re
problems = []
problem_args = []

debug = False
time_regex = "\d\d-\d\d \d\d:\d\d:\d\d"

def debug_log(log):
    if (debug):
        print(log)

class Problems:
    def __init__(self, name, steps, keyword):
      self.name = name
      self.steps = steps
      self.keyword = keyword
    
    def get_first_mandatory_step(self):
        for step in self.steps:
            if step["mandatory"] == True:
                return step
    
    def find_step(self, context, step, log):
        match_str = step["log"].format(problem_args[0])
        index = context.find(match_str)
        debug_log("match_str:{}, index:{}".format(match_str, index))
        if (index != -1):
            start_index = context[:index].rfind("\n")
            if start_index == -1:
                start_index = 0
            end_index = context.find("\n", index)
            log = context[start_index:end_index]
            # debug_log("key_log:{}, start_index:{}, end_index:{}".format(log, start_index, end_index))
            return (True, log)
        return (False, log)
    
    def find_problem(self, context, index):
        start_index = self.find_first_step(context, index)
        if (start_index == -1):
            return (-1, -1)

        first_mandatory_step = self.get_first_mandatory_step()
        mandatory_step_match_str = first_mandatory_step["log"].format(problem_args[0])
        mandatory_step_count = context.count(mandatory_step_match_str, index)
        if (mandatory_step_count <= 1):
            return (start_index, -1)     

        mandatory_step_index = context.find(mandatory_step_match_str, start_index)
        mandatory_step_sec_index = context.find(mandatory_step_match_str, mandatory_step_index + 1)
        end_index = self.find_last_step(context, start_index, mandatory_step_sec_index)
        if (end_index == -1):
            return (start_index, -1)

        return  (start_index, end_index)     

    def find_problem_by_time(self, context, index, target_time):
        if (target_time == False):
            return self.find_problem(context, index)

        start_time = target_time - datetime.timedelta(minutes=2)
        end_time = target_time + datetime.timedelta(minutes=2)
        print("target_time:{}, start_time:{}, end_time:{}".format(target_time, start_time, end_time))
        pattern = re.compile(time_regex)   
        while True:
            start_index, end_index = self.find_problem(context, index)
            debug_log("start_index:{}, end_index:{}".format(start_index, end_index))
            result1 = pattern.findall(context[start_index:end_index])
            for log_time in result1:
                log_time = datetime.datetime.strptime(log_time,'%m-%d %H:%M:%S')
                print(log_time, end_time, start_time)
                if (log_time <= end_time and log_time >= start_time):
                    return (start_index, end_index)
            if (end_index == -1):
                return (-1, -1)
            index = end_index

        return  (0 , 0)    

    def find_first_step(self, context, context_index):
        first_mandatory_step = self.get_first_mandatory_step()
        debug_log("find_fisrt_step, index:{}".format( context_index))
        for inx, step in enumerate(self.steps):
            match_str = step["log"].format(problem_args[0])
            index = context.find(match_str, context_index)
            mandatory_step_match_str = first_mandatory_step["log"].format(problem_args[0])
            mandatory_step_index = context.find(mandatory_step_match_str, context_index)
            debug_log("match_str:{}, index:{},mandatory_step_match_str:{},mandatory_step_index:{} ".format(match_str, index, mandatory_step_match_str, mandatory_step_index))
            if (mandatory_step_index < index):
                continue
            if (index != -1):
                return index
            elif step["mandatory"] == True:
                return -1

        return -1

    def find_last_step(self, context, start_index, end_index):
        return_index = end_index
        debug_log("find_last_step, start_index:{}, end_index:{}".format( start_index, end_index))
        for inx, step in enumerate(self.steps):
            match_str = step["log"].format(problem_args[0])
            index = context.find(match_str, start_index, end_index)
            debug_log("match_str:{}, index:{}".format(match_str, index))
            if (index != -1):
                return_index = context.find("\n", index, end_index)
                continue
            elif step["mandatory"] == True:
                return return_index

        return return_index

    def print_error_log(self, log, context):
        logs = context.splitlines()
        logs = list(filter(lambda x: x.find(self.keyword) != -1, logs))
        log = log.replace("\n", "")
        debug_log("print error log:{}".format(log))
        for inx, line in enumerate(logs):
            if line.find(log) != -1:
                break

        if inx == len(logs) - 1:
            print("not fount any logs")
            return
        
        end_log = inx + 20
        if inx + 20 > len(logs):
            end_log = len(logs)
        start_log = inx - 20
        if inx < 20:
            start_log = inx
        debug_log("print error log, inx:{}, log:{}, log[0]:{}".format(inx, logs[inx], logs[0]))
        inx = inx - start_log
        print("=============================")
        print("=============================")
        print("{} 失败, 相关log如下".format(self.name))
        print("=============================")
        print("=============================")
        debug_log("print error log, start_log_index:{}. end_log_index:{}".format(start_log, end_log))
        for index, line in enumerate(logs[start_log:end_log]):
            if (index == inx):
                print("\n")
            print(line)
            if (index == inx):
                print("\n")
        
    
    def parse_by_time(self, context, target_time):
        # self.dump()
        origin_context = context
        fisrt_step = self.steps[0]
        key_log = ""
        failed = False
        if target_time != False:
            target_time = datetime.datetime.strptime(target_time,'%m-%d %H:%M')
        start_index, end_index =  self.find_problem_by_time(context, 0, target_time)
        if (start_index == -1):
            print("{} 失败, log 未发现{}开始执行的log,可能的原因有 :{}".format(self.name, self.name,  fisrt_step["suggestions"]))
            print(" * * * *      *        *     *   ")
            print(" *           * *       *     *  ")
            print(" * * * *    *   *      *     *      ")
            print(" *         * * * *     *     *   ")
            print(" *        *       *    *     *      ")
            print(" *       *         *   *     * * * *     ")
            return

        while start_index != -1:
            print("=============================")
            debug_log("start_inex:{}, end_index:{}".format(start_index, end_index))
            for inx, step in enumerate(self.steps):
                print("-----------------------")
                print("{} 第{}步:          {}\n".format(self.name, inx + 1, step["name"]))
                result, key_log = self.find_step(context[start_index:end_index], step, key_log)
                if (result):
                    print("{} 第{}步 succeed, 关键log :{}".format(self.name, inx + 1, key_log))
                    print("\n")
                elif (step["mandatory"] == False):
                    print("{} 第{}步:{}失败 , 但这一步不是必要的, 可以继续往下检测".format(self.name, inx + 1, step["name"]))
                else:
                    print("{} 第{}步 失败, 寻找的关键log:{}\n 可能的原因有 :{}".format(self.name, inx + 1, step["log"].format(problem_args[0]), step["suggestions"]))
                    start_index = context.find("\n", start_index + 1)
                    debug_log("start index:{}".format(start_index))
                    failed = True
                    print(" * * * *      *        *     *   ")
                    print(" *           * *       *     *  ")
                    print(" * * * *    *   *      *     *      ")
                    print(" *         * * * *     *     *   ")
                    print(" *        *       *    *     *      ")
                    print(" *       *         *   *     * * * *     ")
                    self.print_error_log(key_log, context)
                    break

            if (failed == False):
                print("{} 成功".format(self.name))
                print("=============================")
                print("\n\n")
                print("   * *      *   *      ")
                print(" *    *     * *               ")
                print(" *    *     * *               ")
                print("   * *      *    *              ")
            
            failed = False
            print("=============================")
            print("=============================")
            start_index, end_index = self.find_problem_by_time(context, end_index, target_time)
        return

    def parse(self, context, time):
        debug_log("parse with time")
        self.parse_by_time(context, False)
        return

    def dump(self):
        print(self.name)
        print(self.steps)

def get_problems_name(problem):
    return problem.name

def load_desc(filename):
    f = open(filename,  encoding='utf-8')
    desc = json.load(f)
    for problem in desc["problems"]:
        problems.append(Problems(problem["name"], problem["steps"], problem["keyword"]))
    return desc

def get_target_problem(desc, problem_name):
    for problem in problems:
        if problem.name == problem_name:
            return problem

def get_log(filenames):
    context = ''
    for file in filenames:
        f = open(file, 'r', encoding='UTF-8')
        context += f.read()
    return context

def parse_args():
    parser = argparse.ArgumentParser(description="auto analysis problems")
    parser.add_argument('--verbose', '-v', action='store_true', help='verbose mode')
    parser.add_argument('--type','-t', required=True, type=str, choices=list(map(get_problems_name, problems)), help='which problem do you want to analysis')
    parser.add_argument('--logfile','-l', type=str, nargs='+', required=True )
    parser.add_argument('--time','-m', type=str, help='timestamp, for example:4-7 14:59')
    parser.add_argument('--args','-a', help='device type, SDcard: sdcard0, nvme ssd: nvme_storage, usb ssd: usb_storage, emmc: emulated', type=str, nargs='+')
    return parser.parse_args() 

desc = load_desc("auto_analysis_desc.json")

args = parse_args()

problem_name = args.type
problem_args = args.args
logfile = args.logfile
target_time = args.time

problem = get_target_problem(desc, problem_name)

logs = get_log(logfile)

if target_time:
    problem.parse_by_time(logs, target_time)
else:
    problem.parse(logs, False)