import cProfile, pstats, sys, os, time
sys.path.insert(0, os.getcwd()); sys.path.insert(0, os.path.join(os.getcwd(), "webapp"))
import api_renter
UID = 9119079238
api_renter.get_me(UID)  # warm
t = time.perf_counter()
pr = cProfile.Profile(); pr.enable()
for _ in range(5): api_renter.get_me(UID, first_name="K")
pr.disable()
print("ms/lan", round((time.perf_counter() - t) * 1000 / 5))
st = pstats.Stats(pr); st.sort_stats("cumulative").print_stats(28)
