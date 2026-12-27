s=open('ctl/controller.cpp').read()
a='''  Occupancy occupancy(problem, 60, 1.0, false);
  RouteSearch search(problem, occupancy);
  std::vector<Plan> plans(problem.trains.size());
  for (const int i : order) {
    Plan plan = search.find(i, true, 0);
    if (plan.empty()) return {};
    occupancy.insert(i, plan);
    plans[static_cast<std::size_t>(i)] = std::move(plan);
  }
  return plans;
'''
b='''  // Demo only: trains already on the line can't be pushed off it. A train that finds no way moves
  // in front of the train charted before it, up to the head of the list, and the chart is drawn again.
  std::vector<int> list = order;
  for (std::size_t redraws = 0; redraws < 40 * order.size(); ++redraws) {
    Occupancy occupancy(problem, 60, 1.0, false);
    RouteSearch search(problem, occupancy);
    std::vector<Plan> plans(problem.trains.size());
    std::size_t k = 0;
    for (; k < list.size(); ++k) {
      const int i = list[k];
      Plan plan = search.find(i, true, 0);
      if (plan.empty()) break;
      occupancy.insert(i, plan);
      plans[static_cast<std::size_t>(i)] = std::move(plan);
    }
    if (k == list.size()) return plans;
    if (k == 0) return {};
    const std::size_t to = redraws < order.size() ? k / 2 : 0;
    std::rotate(list.begin() + static_cast<std::ptrdiff_t>(to), list.begin() + static_cast<std::ptrdiff_t>(k),
                list.begin() + static_cast<std::ptrdiff_t>(k) + 1);
  }
  return {};
'''
assert a in s
s=s.replace(a,b).replace('// Usage: controller CASE','// Changed for the demo: see chart().\n//\n// Usage: controller CASE')
open('solver/controller.cpp','w').write(s)
a='''  const auto departure = [&](int i) {
    const Train& train = problem.trains[static_cast<std::size_t>(i)];
    return train.ops[static_cast<std::size_t>(train.ops[0].next[0])].earliest;
  };
'''
b='''  // Demo only: trains on the line already have entered, so the order of entry comes from a file.
  std::vector<int> entry(n);
  std::ifstream entries(std::string(argv[3]) + ".entry");
  for (int& second : entry) {
    if (!(entries >> second)) return 2;
  }
  const auto departure = [&](int i) { return entry[static_cast<std::size_t>(i)]; };
'''
assert a in s
s=s.replace(a,b);open('solver/controller.cpp','w').write(s)
